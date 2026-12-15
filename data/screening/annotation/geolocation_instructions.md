# Geolocation sheet (Michele)

`geolocation_sheet.csv`: the same 22 claims. For each one, place a point on the claimed site, as you did for Kramatorsk.

- **lat, lon**: decimal degrees, the centre of the claimed building or object.
- **what the point marks**: e.g. "main building of the hypermarket", "collapsed span, road bridge".
- **confidence**: high (seen in photos or video and matched to the image), medium (named building matched on a map), low (approximate).
- **sources used**: links to the photos, videos or reports you matched.

Notes:
- C19 (air bases) and C21 (Wildberries) have two places: put one point per place, on two lines with the same claim_id.
- C17 (Brasov) and C20 (Vylkove) are probably false claims: locate the place the claim names as precisely as the claim allows (the named company site; the town), and say how precise it is.
- C22 (Kramatorsk dormitories) is already done; copy the points from `data/screening/kramatorsk_geolocation.csv`.
- Do not look at any satellite change map of these sites before you finish.
- Google Earth historical imagery (timeline) may be used to locate sites. Place the point where the claim says, not where damage is visible (above all for C01, C02, C17, C20). Use the imagery to locate, not to label: if it contradicts a label, write it in the note column. Record the image date used (e.g. "Google Earth Pro, image of 12 Jul 2024"); do not save Google Earth screenshots in the repository or the paper.
