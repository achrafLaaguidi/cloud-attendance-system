terraform {
  required_version = ">= 1.6.0, < 2.0.0"

  required_providers {
    openstack = {
      source  = "terraform-provider-openstack/openstack"
      version = "~> 3.0"
    }
  }
}

# Authentication stays in the operator's external clouds.yaml.
# Never use an admin cloud or inline passwords in Terraform.
provider "openstack" {
  cloud  = var.cloud_name
  region = var.region_name
}
