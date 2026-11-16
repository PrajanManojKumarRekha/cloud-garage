# The VM can reach out (registry, storage, the internet for the repositories' own builds) and nothing can reach in.
resource "azurerm_virtual_network" "sandbox" {
  address_space       = ["10.77.0.0/24"]
  location            = data.azurerm_resource_group.main.location
  name                = "garage-sandbox-vnet"
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.common_tags
}

resource "azurerm_subnet" "worker" {
  address_prefixes     = ["10.77.0.0/24"]
  name                 = "worker"
  resource_group_name  = data.azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.sandbox.name
}

# Azure's built-in rules already deny inbound from the internet; this explicit rule sits above the built-in
# "allow inbound from the virtual network" rule, so nothing is let in from anywhere. There is no SSH and no open
# port: administer the VM with az vm run-command.
resource "azurerm_network_security_group" "worker" {
  location            = data.azurerm_resource_group.main.location
  name                = "garage-sandbox-nsg"
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.common_tags

  security_rule {
    access                     = "Deny"
    destination_address_prefix = "*"
    destination_port_range     = "*"
    direction                  = "Inbound"
    name                       = "deny-all-inbound"
    priority                   = 4096
    protocol                   = "*"
    source_address_prefix      = "*"
    source_port_range          = "*"
  }
}

resource "azurerm_subnet_network_security_group_association" "worker" {
  network_security_group_id = azurerm_network_security_group.worker.id
  subnet_id                 = azurerm_subnet.worker.id
}

# Outbound only: the NSG above refuses every inbound connection to it.
resource "azurerm_public_ip" "worker" {
  allocation_method   = "Static"
  location            = data.azurerm_resource_group.main.location
  name                = "garage-sandbox-ip"
  resource_group_name = data.azurerm_resource_group.main.name
  sku                 = "Standard"
  tags                = local.common_tags
}

resource "azurerm_network_interface" "worker" {
  location            = data.azurerm_resource_group.main.location
  name                = "garage-sandbox-nic"
  resource_group_name = data.azurerm_resource_group.main.name
  tags                = local.common_tags

  ip_configuration {
    name                          = "primary"
    private_ip_address_allocation = "Dynamic"
    public_ip_address_id          = azurerm_public_ip.worker.id
    subnet_id                     = azurerm_subnet.worker.id
  }
}
