# Phase 2 — OpenStack Terraform infrastructure (k3s VM foundations)

This directory provisions **only** a minimal OpenStack network and virtual machines on the shared DevStack for the `attendance` project. It **does not** install k3s or deploy workloads.

## Architecture

```mermaid
flowchart TD
  T[Terraform + external non-admin clouds.yaml] --> O[OpenStack project: attendance]
  O --> N[Private Neutron network and subnet]
  E[Existing external network - data lookup only] --> R[Managed router]
  R --> N
  N --> S[k3s server VM]
  N --> W[k3s worker VMs]
  E -. optional managed floating IP .-> S
```

Managed: network, subnet, router + interface, security groups and rules, public SSH keypair, one server VM, configurable workers, optionally one floating IP and association. Existing external network, images and flavors are **read-only lookups** and never destroyed.

## Prerequisites — ask Zakaryae

1. Confirm DevStack Keystone, Nova, Neutron, Glance and floating IP routing are operational. Heat/Swift are not required for this particular Terraform stack.
2. Provide a dedicated **non-admin** member identity and a local `clouds.yaml` scoped to project `attendance`. The repository's `docs/TEAM-GUIDE.md` describes existing individual accounts. Prefer per-user credentials, never the shared admin account.
3. Confirm the cloud entry works with `openstack --os-cloud attendance token issue`, and inspect its project ID against `openstack --os-cloud attendance token issue -f json` (do not publish token output).
4. Confirm Nova quota for 1 server and the requested workers; obtain the existing image/flavor names and external network ID:
   ```bash
   openstack --os-cloud attendance network list --external
   openstack --os-cloud attendance image list
   openstack --os-cloud attendance flavor list
   openstack --os-cloud attendance quota show
   ```
5. Use a cloud image that supports cloud-init/SSH and has enough disk for k3s. CirrOS is not suitable for k3s. Flavors may require an admin to create **outside** this project.
6. Ensure the private subnet does not overlap DevStack networks, VPNs, k3s pod CIDR (typically 10.42.0.0/16), or service CIDR (typically 10.43.0.0/16). Default is 10.77.0.0/24.
7. Install Terraform >= 1.6, access to the Terraform registry, and an SSH keypair.

## Local authentication (never commit credentials)

Save the confidential file at `~/.config/openstack/clouds.yaml`, or set `OS_CLIENT_CONFIG_FILE=/secure/location/clouds.yaml`. Set `OS_CLOUD=attendance` if using the OpenStack CLI. The Terraform provider selects the `cloud_name` variable.

If the OpenStack APIs are only accessible through an SSH tunnel, provide secure API connectivity first. A shared SSH connection to the Azure VM does not by itself imply API access from a workstation. Do not open Keystone or other control-plane services publicly simply to make Terraform work.

Never supply a password in `terraform.tfvars`, environment logs or GitHub Actions secrets visible to untrusted jobs. Never run as `admin`.

## Deploy

```bash
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars: replace all placeholders; restrict ssh_allowed_cidr.
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -out=tfplan
terraform show tfplan       # REVIEW all intended resource changes before approval
terraform apply tfplan
terraform output
```

The saved plan can be applied only to the state and configuration it was generated for. Do not run `apply -auto-approve`. From a clean checkout, the generated provider lock file should be committed after `terraform init` in a connected environment.

The default backend is **local**. Terraform state can contain resource metadata and sensitive information: protect it with restrictive file permissions, keep secure backups, and use the **same state** for cleanup. On a shared team environment, configure a secured remote state backend with locking before parallel use. Never commit state. Deleting state does not destroy cloud resources.

## Expected resources and security

- A private Neutron network, subnet, and router attached to an existing external network.
- One server and `worker_count` worker instances, with an existing SSH public key and image.
- Security-group ingress: restricted SSH/22 to server; Kubernetes API TCP/6443 from the node SG; kubelet TCP/10250 from server to workers and worker to server; optional Flannel VXLAN UDP/8472 strictly within node/server SGs; TCP/80 and 443 only if explicitly enabled. IPv4 egress is permitted for updates, DNS, and image pulls.
- No public Kafka, PostgreSQL, kubelet, Flannel or NodePort access. All workers remain private. The server gets a floating IP only if `allocate_floating_ip=true`.
- Tiny flavors are a starting point for VM provisioning, **not** proof the entire face recognition + Kafka + PostgreSQL deployment fits. 1 GiB workers may not be enough for real workloads. Watch disk, CPU, memory and DevStack overcommit.

When using floating IP routing in DevStack nested inside Azure, a floating IP may be *allocated but unreachable from the public internet* without additional routing/tunneling. The recommended admin path is an SSH bastion/VPN with a restricted source CIDR.

## Validate after apply

```bash
openstack --os-cloud attendance network show attendance-k3s-network
openstack --os-cloud attendance server list
openstack --os-cloud attendance security group list
terraform output -json
terraform plan   # expect: No changes.
```

Check instances become ACTIVE, verify private ping/SSH between nodes where permitted, and verify admin SSH via approved tunnel/bastion. OS_USERNAME / project and actual cloud session must be verified before running actions.

## Cleanup — inspect plan first

```bash
terraform plan -destroy -out=destroy.tfplan
terraform show destroy.tfplan
terraform apply destroy.tfplan
# equivalent interactive command, if preferred:
# terraform destroy
```

**Warning:** cleanup destroys every Terraform-managed instance and attached disks in this state. Back up anything important beforehand. Shared external network, pre-existing image and flavors are not managed and remain intact. Do not run destroy against another teammate's state.

## Troubleshooting

- `401`: incorrect or expired non-admin credentials; check `clouds.yaml`.
- `403`: project role/quota insufficient; request project-scoped authorization, do **not** switch to admin.
- `No external network`: ask Zakaryae for correct external network ID and floating IP quota.
- `No valid host`: Nova compute capacity/flavor mismatch or insufficient RAM.
- `No bootable image`: CirrOS is not a k3s image; use a small supported Ubuntu/Debian cloud image.
- `SSH timeout`: check floating IP routing, Azure NSGs, security group, SSH CIDR and bastion/tunnel.
- `terraform destroy` fails: preserve state and logs, repair broken dependency or permission, retry from the same state. Never delete state to "fix" the error.

## Validation record

The repository integration does not provide the confidential cloud config or a running DevStack shell. Static file review only has been performed; `terraform init/validate/plan/apply/destroy` and live resource verification remain **UNVERIFIED**. Use CHECKPOINT.md to record real tests.
