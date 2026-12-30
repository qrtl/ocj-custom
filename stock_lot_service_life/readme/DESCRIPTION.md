This module shows how old a serial/lot number is and when its service life ends, on the
serial/lot number and in the stock list by location.

The service life in years is set on the product. It is counted from the first receipt
date of the serial/lot number:

- **Year of Service**: 1 in the first year after the first receipt, 2 in the second, and
  so on;
- **End of Service Life**: the first receipt date plus the service life;
- **Remaining Life (Months)**: whole months left until that date.

The first receipt date is filled in when the serial/lot number is received from a
supplier into stock, and follows a correction of the date of that receipt. A date that
was entered or imported and differs from the receipt is not changed. Stock brought in by
an inventory adjustment gets no date, since the day of the count says nothing about the
age of the item. Inventory administrators can edit the date on the form.

Serial/lot numbers received before this module is installed have no first receipt date
until one is entered or imported.

The end of the service life is information only: it does not block or reserve anything
differently, unlike the expiration dates of Odoo.
