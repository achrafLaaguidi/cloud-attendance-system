locals {
  # All managed resources are named with a unique prefix and live in the selected project.
  tags = ["cloud-attendance", "terraform", "k3s"]
}

# Existing shared infrastructure is looked up, NEVER created or destroyed here.
data "openstack_networking_network_v2" "external" {
  network_id = var.external_network_id
}

data "openstack_images_image_v2" "node" {
  name        = var.image_name
  most_recent = true
}

data "openstack_compute_flavor_v2" "server" {
  name = var.server_flavor_name
}

data "openstack_compute_flavor_v2" "worker" {
  name = var.worker_flavor_name
}

resource "openstack_networking_network_v2" "private" {
  name           = "${var.name_prefix}-network"
  admin_state_up = true
  tags           = local.tags
}

resource "openstack_networking_subnet_v2" "private" {
  name            = "${var.name_prefix}-subnet"
  network_id      = openstack_networking_network_v2.private.id
  cidr            = var.subnet_cidr
  ip_version      = 4
  dns_nameservers = var.dns_nameservers
}

resource "openstack_networking_router_v2" "private" {
  name                = "${var.name_prefix}-router"
  admin_state_up      = true
  external_network_id = data.openstack_networking_network_v2.external.id
  tags                = local.tags
}

resource "openstack_networking_router_interface_v2" "private" {
  router_id = openstack_networking_router_v2.private.id
  subnet_id = openstack_networking_subnet_v2.private.id
}

resource "openstack_compute_keypair_v2" "operator" {
  name       = "${var.name_prefix}-key"
  public_key = trimspace(file(pathexpand(var.ssh_public_key_path)))
}

resource "openstack_networking_secgroup_v2" "nodes" {
  name                 = "${var.name_prefix}-nodes"
  description          = "Minimal inbound access for k3s nodes. Egress uses Neutron defaults."
  delete_default_rules = true
}

resource "openstack_networking_secgroup_v2" "server" {
  name                 = "${var.name_prefix}-server"
  description          = "Server-only SSH, Kubernetes API and optional ingress."
  delete_default_rules = true
}

# Outbound is explicitly allowed for DNS, updates, container pulls and API access.
resource "openstack_networking_secgroup_rule_v2" "egress_ipv4" {
  direction         = "egress"
  ethertype         = "IPv4"
  security_group_id = openstack_networking_secgroup_v2.nodes.id
}
resource "openstack_networking_secgroup_rule_v2" "server_egress_ipv4" {
  direction         = "egress"
  ethertype         = "IPv4"
  security_group_id = openstack_networking_secgroup_v2.server.id
}

resource "openstack_networking_secgroup_rule_v2" "ssh" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  remote_ip_prefix  = var.ssh_allowed_cidr
  security_group_id = openstack_networking_secgroup_v2.server.id
}

resource "openstack_networking_secgroup_rule_v2" "k3s_api_nodes" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 6443
  port_range_max    = 6443
  remote_group_id   = openstack_networking_secgroup_v2.nodes.id
  security_group_id = openstack_networking_secgroup_v2.server.id
}

resource "openstack_networking_secgroup_rule_v2" "k3s_api_server" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 6443
  port_range_max    = 6443
  remote_group_id   = openstack_networking_secgroup_v2.server.id
  security_group_id = openstack_networking_secgroup_v2.server.id
}

# Worker kubelet API accepts traffic from the server; server kubelet from workers.
resource "openstack_networking_secgroup_rule_v2" "worker_kubelet" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 10250
  port_range_max    = 10250
  remote_group_id   = openstack_networking_secgroup_v2.server.id
  security_group_id = openstack_networking_secgroup_v2.nodes.id
}
resource "openstack_networking_secgroup_rule_v2" "server_kubelet" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 10250
  port_range_max    = 10250
  remote_group_id   = openstack_networking_secgroup_v2.nodes.id
  security_group_id = openstack_networking_secgroup_v2.server.id
}

# Flannel peer traffic is restricted to nodes (including server-to-server or worker-to-worker).
resource "openstack_networking_secgroup_rule_v2" "vxlan" {
  for_each = var.enable_flannel_vxlan ? {
    "nodes-from-nodes"  = [openstack_networking_secgroup_v2.nodes.id, openstack_networking_secgroup_v2.nodes.id]
    "nodes-from-server" = [openstack_networking_secgroup_v2.nodes.id, openstack_networking_secgroup_v2.server.id]
    "server-from-nodes" = [openstack_networking_secgroup_v2.server.id, openstack_networking_secgroup_v2.nodes.id]
    "server-from-server" = [openstack_networking_secgroup_v2.server.id, openstack_networking_secgroup_v2.server.id]
  } : {}

  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "udp"
  port_range_min    = 8472
  port_range_max    = 8472
  security_group_id = each.value[0]
  remote_group_id   = each.value[1]
}

resource "openstack_networking_secgroup_rule_v2" "ingress_http" {
  count             = var.enable_ingress ? 1 : 0
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 80
  port_range_max    = 80
  remote_ip_prefix  = var.ingress_allowed_cidr
  security_group_id = openstack_networking_secgroup_v2.server.id
}

resource "openstack_networking_secgroup_rule_v2" "ingress_https" {
  count             = var.enable_ingress ? 1 : 0
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 443
  port_range_max    = 443
  remote_ip_prefix  = var.ingress_allowed_cidr
  security_group_id = openstack_networking_secgroup_v2.server.id
}

resource "openstack_compute_instance_v2" "server" {
  name        = "${var.name_prefix}-server"
  image_id    = data.openstack_images_image_v2.node.id
  flavor_id   = data.openstack_compute_flavor_v2.server.id
  key_pair    = openstack_compute_keypair_v2.operator.name
  config_drive = true
  security_groups = [
    openstack_networking_secgroup_v2.nodes.name,
    openstack_networking_secgroup_v2.server.name
  ]
  network {
    uuid = openstack_networking_network_v2.private.id
  }
  depends_on = [openstack_networking_router_interface_v2.private]
}

resource "openstack_compute_instance_v2" "worker" {
  count        = var.worker_count
  name         = format("%s-worker-%02d", var.name_prefix, count.index + 1)
  image_id     = data.openstack_images_image_v2.node.id
  flavor_id    = data.openstack_compute_flavor_v2.worker.id
  key_pair     = openstack_compute_keypair_v2.operator.name
  config_drive = true
  security_groups = [
    openstack_networking_secgroup_v2.nodes.name
  ]
  network {
    uuid = openstack_networking_network_v2.private.id
  }
  depends_on = [openstack_networking_router_interface_v2.private]
}

# This resource is optional; only the server is externally addressed.
resource "openstack_networking_floatingip_v2" "server" {
  count = var.allocate_floating_ip ? 1 : 0
  pool  = data.openstack_networking_network_v2.external.name
}

resource "openstack_compute_floatingip_associate_v2" "server" {
  count       = var.allocate_floating_ip ? 1 : 0
  floating_ip = openstack_networking_floatingip_v2.server[0].address
  instance_id = openstack_compute_instance_v2.server.id
}
