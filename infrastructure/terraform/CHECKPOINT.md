# Terraform OpenStack IaC checkpoint

Branch: `feature/openstack-terraform-k3s-infra`

| Requirement | Status | Evidence / outstanding work |
|---|---|---|
| Terraform source for private network/subnet/router | PARTIAL | Defined in main.tf; validate against installed OpenStack provider |
| Restricted security groups | PARTIAL | Rules in main.tf; validate plan and Neutron behavior |
| Non-admin clouds.yaml | UNVERIFIED | Obtain from Zakaryae, verify dedicated attendance project |
| Public SSH keypair and VM definitions | PARTIAL | Defined in main.tf; select available image/flavors |
| Server and configurable worker instances | PARTIAL | Defined in main.tf; live deployment not tested |
| Variables, outputs, example tfvars | PARTIAL | Files exist; provider/schema checks pending |
| State/credentials excluded from Git | PARTIAL | Ignore rules added; confirm no secrets in full history |
| Terraform init, fmt, validate | UNVERIFIED | Terraform CLI not available in current environment |
| Reviewed terraform plan | UNVERIFIED | Needs actual non-admin cloud and installed provider |
| Apply from clean checkout | UNVERIFIED | Requires approved real DevStack access |
| Destroy and resource cleanup | UNVERIFIED | Requires explicit authorization and state from apply |
| AI prompt logging | PARTIAL | prompts.md records this task and source instruction |

**Readiness: NOT YET VERIFIED.** Do not mark apply or destroy PASS until actual commands and evidence are collected. No changes have been applied to DevStack.

## Owner and acceptance record

- OpenStack project, cloud credentials, quota, image/flavors: **Zakaryae**, date **TBD**.
- Terraform init/validate/plan and reviewed apply/destroy demonstration: **Infrastructure owner (TBD)**, date **TBD**.
- Accept when a clean checkout successfully applies, verifies ACTIVE instances and Neutron connectivity, achieves a no-op second plan, and destroys only owned resources.
