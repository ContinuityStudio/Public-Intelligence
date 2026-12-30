-- One row per service request that counts as a water fault, with its measure group and ward.
{{ fault_report_rows(ref('c3_water_measure_group')) }}
