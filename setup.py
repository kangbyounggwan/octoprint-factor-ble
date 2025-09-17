# -*- coding: utf-8 -*-
from setuptools import setup

plugin_identifier = "factor_ble"
plugin_package = "octoprint_factor_ble"
plugin_name = "BLE-Plugin from FACTOR"
plugin_version = "0.1.0"
plugin_description = "BLE provisioning & status exchange for OctoPrint (advertise, Wi-Fi setup, firmware info)"
plugin_author = "FACTOR"
plugin_author_email = "tlvh109@gmail.com"
plugin_url = "https://github.com/kangbyounggwan/octoprint-factor-ble"
plugin_license = "AGPLv3"

plugin_requires = [
    "bluezero>=0.8",
    "dbus-next>=0.2"
]

plugin_additional_data = []
plugin_additional_packages = []
plugin_ignored_packages = []

plugin_additional_setup_parameters = {}

setup(
    name=".".join(["octoprint", plugin_identifier]),
    version=plugin_version,
    description=plugin_description,
    author=plugin_author,
    author_email=plugin_author_email,
    url=plugin_url,
    license=plugin_license,
    packages=[plugin_package],
    package_data={plugin_package: []},
    include_package_data=True,
    install_requires=plugin_requires,
    entry_points={
        "octoprint.plugin": [
            "{} = {}:FactorBlePlugin".format(plugin_identifier, plugin_package)
        ]
    },
)
