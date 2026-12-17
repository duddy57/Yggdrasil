output "public_ips" {
  value = merge(
    {
      asgard = oci_core_instance.asgard.public_ip
    },
    {
      for name, instance in oci_core_instance.amd :
      lower(name) => instance.public_ip
    }
  )
}
