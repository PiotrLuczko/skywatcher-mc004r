/** PIC16F886 register addresses and bits (DS40001291H, figure 2-6 and tables 2-1 … 2-4). */

export const Register = Object.freeze({
  INDF: 0x00, PCL: 0x02, STATUS: 0x03, FSR: 0x04, PORTA: 0x05, PORTB: 0x06, PORTC: 0x07, PORTE: 0x09, PCLATH: 0x0a,
  INTCON: 0x0b, PIR1: 0x0c, PIR2: 0x0d, TMR2: 0x11, T2CON: 0x12, CCPR1L: 0x15, CCP1CON: 0x17, RCSTA: 0x18, TXREG: 0x19,
  RCREG: 0x1a, CCPR2L: 0x1b, CCP2CON: 0x1d,
  OPTION_REG: 0x81, TRISA: 0x85, TRISB: 0x86, TRISC: 0x87, TRISE: 0x89, PIE1: 0x8c, PIE2: 0x8d, PR2: 0x92, IOCB: 0x96,
  TXSTA: 0x98, SPBRG: 0x99,
  EEDAT: 0x10c, EEADR: 0x10d, EEDATH: 0x10e, EEADRH: 0x10f,
  EECON1: 0x18c, EECON2: 0x18d,
});

export const Status = Object.freeze({ C: 0x01, DC: 0x02, Z: 0x04, PD: 0x08, TO: 0x10, RP: 0x60, IRP: 0x80 });
export const Intcon = Object.freeze({ RBIF: 0x01, INTF: 0x02, T0IF: 0x04, RBIE: 0x08, INTE: 0x10, T0IE: 0x20, PEIE: 0x40, GIE: 0x80 });
export const Pir1 = Object.freeze({ TMR2IF: 0x02, TXIF: 0x10, RCIF: 0x20 });
export const Pir2 = Object.freeze({ EEIF: 0x10 });
export const Rcsta = Object.freeze({ OERR: 0x02, FERR: 0x04, CREN: 0x10, SPEN: 0x80 });
export const Txsta = Object.freeze({ TRMT: 0x02, BRGH: 0x04, TXEN: 0x20 });
export const T2con = Object.freeze({ TMR2ON: 0x04 });
export const Eecon1 = Object.freeze({ RD: 0x01, WR: 0x02, WREN: 0x04, EEPGD: 0x80 });

const DATA_ADDRESSES = 0x200;
const SHARED_IN_ALL_BANKS = [Register.INDF, Register.PCL, Register.STATUS, Register.FSR, Register.PCLATH, Register.INTCON];
const COMMON_RAM_OFFSET = 0x70;
const MIRRORS = new Map([[0x101, 0x01], [0x181, 0x81], [0x106, 0x06], [0x186, 0x86]]);

/** A 9-bit data address -> its single physical address (registers mirrored across banks, shared area 0x70–0x7F). */
export const PHYSICAL_ADDRESS = Uint16Array.from({ length: DATA_ADDRESSES }, (_, address) => {
  const offset = address & 0x7f;
  if (offset >= COMMON_RAM_OFFSET || SHARED_IN_ALL_BANKS.includes(offset)) return offset;
  return MIRRORS.get(address) ?? address;
});
