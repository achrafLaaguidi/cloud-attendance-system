variable "cloud_name" {
  description = "Named NON-ADMIN cloud in an external clouds.yaml, scoped to the dedicated project."
  type        = string
  default     = "attendance"
  validation {
    condition     = length(trimspace(var.cloud_name)) > 0 && !can(regex("(?i)admin", var.cloud_name))
    error_message = "Select a non-admin cloud name."
  }
}

variable "region_name" {
  description = "OpenStack region exposed by the chosen cloud."
  type        = string
  default     = "RegionOne"
}

variable "name_prefix" {
  description = "Unique prefix for resources owned by this stack."
  type        = string
  default     = "attendance-k3s"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,28}$", var.name_prefix))
    error_message = "Use 3-29 lowercase letters, numbers or hyphens; start with a letter."
  }
}

variable "external_network_id" {
  description = "Existing external/provider network ID, supplied by Zakaryae. Never managed or destroyed by this stack."
  type        = string
}

variable "subnet_cidr" {
  description = "Private network CIDR; must not overlap existing networks or k3s pod/service CIDRs."
  type        = string
  default     = "10.77.0.0/24"
  validation {
    condition     = can(cidrhost(var.subnet_cidr, 1))
    error_message = "Must be a valid IPv4 CIDR."
  }
}

variable "dns_nameservers" {
  description = "DNS resolvers reachable from OpenStack instances."
  type        = list(string)
  default     = ["1.1.1.1"]
}

variable "ssh_allowed_cidr" {
  description = "Explicit trusted administrator source CIDR. Never use 0.0.0.0/0."
  type        = string
  validation {
    condition     = can(cidrhost(var.ssh_allowed_cidr, 0)) && var.ssh_allowed_cidr != "0.0.0.0/0"
    error_message = "Specify a trusted restricted CIDR, such as 198.51.100.4/32 (example only)."
  }
}

variable "ssh_public_key_path" {
  description = "Path to an existing SSH public key file on the machine running Terraform."
  type        = string
}

variable "image_name" {
  description = "Name of an existing lightweight x86_64 cloud image (for example Ubuntu minimal); verify in Glance."
  type        = string
}

variable "server_flavor_name" {
  description = "Name of an existing k3s server flavor (recommended at least 2 vCPU, 2 GiB RAM)."
  type        = string
}

variable "worker_flavor_name" {
  description = "Name of an existing worker flavor (recommended at least 1 vCPU, 1-2 GiB RAM)."
  type        = string
}

variable "worker_count" {
  description = "Number of worker VMs; keep low on DevStack."
  type        = number
  default     = 1
  validation {
    condition     = var.worker_count >= 1 && var.worker_count <= 3 && floor(var.worker_count) == var.worker_count
    error_message = "worker_count must be an integer between 1 and 3."
  }
}

variable "allocate_floating_ip" {
  description = "Allocate one floating IP for the server only; workers remain private."
  type        = bool
  default     = true
}

variable "enable_ingress" {
  description = "Open TCP 80/443 to ingress_allowed_cidr on the server (disabled by default)."
  type        = bool
  default     = false
}

variable "ingress_allowed_cidr" {
  description = "Ingress source CIDR, only used when enable_ingress is true."
  type        = string
  default     = "0.0.0.0/0"
}

variable "enable_flannel_vxlan" {
  description = "Allow UDP 8472 between cluster nodes for Flannel VXLAN; disable if selecting another k3s CNI."
  type        = bool
  default     = true
}
