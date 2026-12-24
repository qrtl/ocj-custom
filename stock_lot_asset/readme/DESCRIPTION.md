This module capitalises a serial number the first time it is installed and shows its book value on the serial number.

When the first installation date of a serial number is set, its asset category is flagged *Capitalize* and its product is equipment (product kind):

- one journal entry moves the serial number's stock value from the stock valuation account to the fixed asset account of its product category;
- the cost of the serial number is set to 0, so it no longer counts in the stock value wherever it is kept afterwards;
- the acquisition value, the capitalisation date and the useful life are stored on the serial number.

Monthly depreciation, accumulated depreciation and book value are computed from these three values: straight-line by whole months, the month of capitalisation counted in full. No depreciation entry is posted and no asset record is created; the figures are a management view for companies that keep their fixed asset register in another system.

A serial number that cannot be capitalised (no stock value, a missing setting, a locked period) is left as it is with the reason in its chatter, so the stock operation that installed it is not blocked. The filter *Installed, Not Capitalised* on serial numbers lists them, and the *Capitalise* button retries.

Depreciation stops on the day the serial number leaves stock to an inventory loss or scrap location, and resumes if it comes back. A capitalised serial number that re-enters valued stock has its cost set back to 0.
