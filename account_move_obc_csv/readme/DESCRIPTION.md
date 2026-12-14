This module exports the journal entries of a period, once, as a CSV file
to be imported into the OBC accounting system (Kanjo Bugyo i-series, "OBC
receiving format" with the item codes in the first line).

The journal items are not exported one by one. They are summed per
account, sub-account, department and tax into one OBC entry per journal
and day. Cost of sales of invoices, and journals set so, make one entry
dated the last day of the month.

Tax journal items are not exported as rows. The tax amount of an entry is
split over the journal items it taxes, and each taxed row carries its
amount before tax and its tax amount, so that OBC books the tax as Odoo
calculated it. A tax journal item with no taxed journal item, such as
import consumption tax entered alone, is exported as a row of its own on
the tax account, with its tax category and the tax as its amount.

The export depends on the report_csv module from OCA.
