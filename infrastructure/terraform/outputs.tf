output "network_id" {
  description = "Terraform-owned private network."
  value       = openstack_networking_network_v2.private.id
}

output "subnet_id" {
  value = openstack_networking_subnet_v2.private.id
}

output "router_id" {
  value = openstack_networking_router_v2.private.id
}

output "server_id" {
  value = openstack_compute_instance_v2.server.id
}

output "server_private_ip" {
  value = openstack_compute_instance_v2.server.access_ip_v4
}

output "server_floating_ip" {
  value = var.allocate_floating_ip ? openstack_networking_floatingip_v2.server[0].address : null
}

output "worker_ids" {
  value = openstack_compute_instance_v2.worker[*].id
}

output "worker_private_ips" {
  value = openstack_compute_instance_v2.worker[*].access_ip_v4
}

output "security_group_ids" {
  value = {
    nodes  = openstack_networking_secgroup_v2.nodes.id
    server = openstack_networking_secgroup_v2.server.id
  }
}

output "ssh_example" {
  description = "SSH access example when using a floating IP. Supply your own private key path."
  value       = var.allocate_floating_ip ? "ssh -i ~/.ssh/your_private_key ubuntu@${openstack_networking_floatingip_v2.server[0].address}" : "No floating IP; use a private jump host or VPN."
}
