This module narrows the destination choices around locked locations
(**Block Stock Entrance**, from `stock_location_lockdown`).

- On a receipt whose operation type delivers into a locked location, the
  transfer's **Destination Location** offers only that location and the
  locations under it. The locked location itself stays selectable: putaway
  rules apply to it, and the lines are chosen under it.
- On the detailed operations of any transfer, the **Store To** of each line no
  longer offers locked locations, since validating stock into one is refused.

The transfer's destination is not narrowed on other transfers: an internal
transfer may leave the warehouse its operation type delivers into. The Barcode
app uses its own views and is not affected.
