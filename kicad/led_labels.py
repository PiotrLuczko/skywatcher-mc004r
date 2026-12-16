"""The function labels printed under the diagnostic LEDs, per board in variants.py: the board scripts print them, the
bring-up map and the order guide name the LEDs with them. Order = the THT board's row from left to right."""

SMD = {'D18': 'IN', 'D10': '5V', 'D11': 'COM', 'D12': 'RC4', 'D21': 'MOT', 'D22': 'OUT', 'D23': 'PIC', 'D24': 'ENC',
       'D25': 'M>', 'D26': 'M<', 'D27': 'E1', 'D28': 'E2', 'D29': 'E3', 'D30': 'E4'}
THT = {'D18': '12V IN', 'D10': '5V', 'D11': 'COM', 'D12': 'RC4', 'D21': '12V MOT', 'D22': '12V OUT', 'D23': '5V PIC',
       'D24': '5V ENC', 'D25': 'MOT >', 'D26': 'MOT <', 'D27': 'ENC1', 'D28': 'ENC2', 'D29': 'ENC3', 'D30': 'ENC4'}
BY_BOARD = {'smd4': SMD, 'tht': THT}
