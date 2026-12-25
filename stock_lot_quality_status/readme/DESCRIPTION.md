This module adds a configurable **quality status** to serial/lot numbers.

A dedicated `stock.lot.quality.status` model holds the available statuses, so
they can be maintained by users instead of being hard-coded. Each lot/serial
number can then be assigned one of these statuses.

The module provides the model and the configuration UI but does not ship any
predefined statuses, so the classification can be tailored to each deployment
(for example through a company-specific data module).

Each status carries:

- a **major category** used as the aggregation axis for inventory and
  accounting reports;
- a **shippability** flag (shippable / conditional / not shippable) shown with a
  colour in the list;
- an optional **shippability note** for qualifiers such as *ship A-grade first*
  or *repair vendor only*;
- a **shipping priority** for ordering shippable stock; and
- a **default** flag so newly created lots/serials receive a status
  automatically.

A stock move can also carry a quality status: the status its units are
requested in (on a delivery) or expected in (on a receipt). Moves of the same
product with different statuses are not merged. The status on a move does not
change the status of the serial/lot numbers it receives or delivers.

Only inventory administrators can change the quality status of an existing
lot/serial number, or create one with another status than the default.
Inventory users can still create one with the default status and edit its
other fields; a write that keeps the status as it is passes too. Only
processes that run as superuser or under sudo, such as the interfaces, are
exempt; a user's own import follows that user's rights.

Beyond that, the status is informational. It is intended as a foundation for
features that act on it — for example restricting whether stock with a given
quality status can be shipped, or automating status transitions on receipt and
repair returns — which can be layered on top in separate modules.
