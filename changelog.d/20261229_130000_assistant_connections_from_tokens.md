### Fixed

- An assistant is listed on the AI assistant page, and can be disconnected, whenever the person holds a live token from it, even after something else has deleted the approval the token was issued from. Before, it showed as not connected and Disconnect gave a 404 while the token still worked.
- Disconnect now also expires the person's approvals of that assistant that it had not yet exchanged, and locks the person's refresh tokens for it first. Before, an approval could still be exchanged for tokens afterwards, and a refresh happening at the same moment could leave a working access token behind.
