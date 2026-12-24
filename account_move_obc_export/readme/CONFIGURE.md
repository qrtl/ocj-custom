- Give the accounts the OBC account codes. For an account that stands
  for an OBC sub-account, join the account code and the sub-account code
  with a period: `111.2` is exported as account `111`, sub-account `2`.
- Set *OBC Department Code* in the analytic accounts that stand for a
  department. Only income and expense journal items carry a department;
  the others are exported with the default department code.
- Give the customers and vendors the partner code of OBC as their
  *Reference*. A contact is exported with the reference of its company.
  Partners without one are exported with no code, which OBC books under
  its "other" partner.
- Set *OBC Tax Category* and *OBC Tax Rate Type* in every tax that is
  used, 0% taxes included. The export stops, taking no journal entry, on
  an entry with a tax that has no category, or with a journal item that
  has more than one tax.
- In the journals (*Advanced Settings \> OBC Export*), tick *Exclude from
  OBC Export* for the journals that must not reach OBC, and set *OBC
  Aggregation* to *Per Month* for the journals to sum into one month-end
  entry, such as the inventory valuation journal.
- In *Accounting \> Configuration \> Settings \> OBC Export*, set the
  department code to export for journal items without a department.
