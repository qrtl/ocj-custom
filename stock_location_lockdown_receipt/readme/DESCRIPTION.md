This module narrows the destination choices of a receipt whose operation type
delivers into a locked location (**Block Stock Entrance**, from
`stock_location_lockdown`).

- On the transfer, the **Destination Location** offers only the locked default
  destination and the locations under it. The locked location itself stays
  selectable: putaway rules apply to it, and the lines are chosen under it.
- On the detailed operations of a receipt, the **Store To** of each line no
  longer offers locked locations, since validating stock into one is refused.

Apart from that, other transfers are not changed: a receipt whose default
destination is not locked, deliveries and internal transfers keep the standard
choices. The Barcode app uses its own views and is not affected.
