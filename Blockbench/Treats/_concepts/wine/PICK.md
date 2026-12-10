# item concept: rose-wine

Subject: Marriage_RoseWine: a bottle of rose wine (a stamina/speed effect, shared with a spouse within 8 blocks). Held and drunk like a vanilla potion; must read as 'wine for two' at 64 px.

**Chosen: 1 (slim-bottle)** -> `chosen.png`

Why: Scores: 1=10, 2=6 (the vanilla potion's flask: not distinct), 3=8 (the wicker sleeve hides the rose glass that sells it), 4=8 (dark glass loses the rose color). The slim bottle with a ribbon bow reads 'wine for two' at 64 px.

## Build notes (concept -> model)

Base: vanilla Potion.blockymodel for scale and craft (11x15x15 body, 5x5 neck, cork box 5x5x5 rotated 22.5 on Y, Scale 2); ours is taller and slimmer: 7x11x7 body, 5x2x5 shoulder, 3x6x3 neck, 3x3x3 cork. Glass is a translucent-looking pale rim (lighter edge texels) over rose wine (#782840..#f6b4c4) with a liquid line 2 texels under the shoulder. Ribbon: a red 4x1x4 band round the neck plus a bow made of two 0-thickness alpha cards and two tails. Carried from 4: a gold foil band under the cork. Label: a cream band with a small rose heart painted on the body front. Dropped: separate glasses.

## The four directions

1. slim-bottle: A tall slim rose bottle: body, shoulder, long neck, cork, a red ribbon bow at the neck, a cream label.
2. potion-flask: The vanilla potion's squat flask, pale glass with rose wine inside, cork and ribbon.
3. wicker-sleeve: A rose bottle sitting in a wicker sleeve, cork, ribbon at the neck.
4. foil-and-heart: A dark rose bottle with a gold foil capsule and a big heart label.

The concept sets silhouette, palette, motifs and where the signature sits. Texel detail, box counts and UVs come from the vanilla craft rules, not from the image.
