"""Require all six original top-level cases exactly once, without skips."""
import sys
import xml.etree.ElementTree as ET

expected = {
    'uart_receive_and_echo_has_exact_bit_timing',
    'uart_false_start_is_rejected',
    'i2c_target_acknowledges_address_and_data',
    'i2c_wrong_address_is_nacked_and_never_drives_high',
    'spi_target_shifts_response_and_captures_command',
    'spi_chip_select_abort_releases_miso',
}
suite = ET.parse(sys.argv[1])
actual = [case.get('name', '') for case in suite.findall('.//testcase')]
if sorted(actual) != sorted(expected) or any(
        suite.findall('.//' + tag) for tag in ('error', 'failure', 'skipped')):
    raise SystemExit(f'Expected six passing cocotb tests. Inspect {sys.argv[1]} ({actual})')
print('PASS all six fallback cases')
