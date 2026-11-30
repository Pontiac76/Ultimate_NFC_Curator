import builtins
import ipaddress
import unittest
from unittest.mock import patch

import u2_common


class ImmediateExecutor:
    def __init__(self, max_workers=None):
        self.max_workers = max_workers

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def map(self, function, iterable):
        return map(function, iterable)


class U2DiscoveryTests(unittest.TestCase):
    def test_wide_interface_is_projected_to_address_local_24(self):
        addr_json = '[{"ifname":"eth0","addr_info":[{"local":"192.168.4.28","prefixlen":16}]}]'
        with patch.object(u2_common.subprocess, "check_output", return_value=addr_json.encode()):
            self.assertEqual(u2_common.get_lan_networks(as_24=True), [ipaddress.ip_network("192.168.4.0/24")])
            self.assertEqual(u2_common.get_lan_networks(), [ipaddress.ip_network("192.168.0.0/16")])

    def test_full_scan_stops_before_fourth_consecutive_empty_subnet(self):
        networks = [ipaddress.ip_network("192.168.0.0/16")]
        checked_hosts = []
        log = []

        def tcp_probe(host, port, timeout):
            checked_hosts.append(host)
            octets = host.split(".")
            return octets[3] == "1" and int(octets[2]) <= 8

        with (
            patch.object(u2_common, "load_state_host", return_value=None),
            patch.object(u2_common, "neighbor_ultimate_hosts", return_value=[]),
            patch.object(u2_common, "get_lan_networks", side_effect=[[ipaddress.ip_network("192.168.4.0/24")], networks]),
            patch.object(u2_common, "fallback_hosts", return_value=[]),
            patch.object(u2_common, "ThreadPoolExecutor", ImmediateExecutor),
            patch.object(u2_common, "tcp_open", side_effect=tcp_probe),
            patch.object(u2_common, "looks_like_ultimate", return_value=False),
            patch.object(builtins, "print", side_effect=lambda *args, **kwargs: log.append(" ".join(map(str, args)))), 
        ):
            self.assertIsNone(u2_common.discover_ultimate(verbose=True, full_scan=True))

        self.assertIn("192.168.11.1", checked_hosts)
        self.assertNotIn("192.168.12.1", checked_hosts)
        self.assertTrue(any("next would be 192.168.12.0/24" in line for line in log))


if __name__ == "__main__":
    unittest.main()
