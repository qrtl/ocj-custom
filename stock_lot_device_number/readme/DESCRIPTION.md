This module adds a **Device Number / PIN Code** field to serial/lot numbers, for
the identifier that some manufacturers give a unit besides its serial number (for
example the device number of ResMed units and the PIN code of Fisher & Paykel
units).

The field is optional, because the number is often known only some time after the
unit is received. It is not copied when a serial/lot number is duplicated, and
its changes are logged in the chatter.
