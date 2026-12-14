"""Starting shop catalog: ready-made pieces from the Channapatna and Ilkal clusters.

Images are files in the web app's public folder (web/apps/web/public/products), served by the
same origin as the app. Prices are list prices in paise. No ratings or review counts are seeded:
the shop shows none until real buyers leave them.
"""

from __future__ import annotations

TOY_CARE = "Wipe with a dry cloth. Keep away from water and direct sun to keep the lacquer bright."

# product_id, title, category, craft, cluster, price (Rs), mrp (Rs or None), images, stock, description, highlights
PRODUCTS = [
    ("stacking-rings", "Rainbow stacking ring tower", "toys", "channapatna", "channapatna", 449, 549,
     ["stacking-rings"], 24,
     "A turned-wood tower of eleven lacquered rings with a little clown on top. Children sort the "
     "rings by size and colour; the rounded edges are smooth enough for small hands.",
     ["Turned wood, lacquer finish", "11 rings with a clown topper", "About 30 cm tall", TOY_CARE]),
    ("bear-stackers", "Bear stacking toys, set of 3", "toys", "channapatna", "channapatna", 649, 799,
     ["bear-stackers"], 12,
     "Three wooden bear stackers: one in pastel rings, one in polka-dot browns and one in plain "
     "natural wood. Each bear head sits on a peg over its stack of rings.",
     ["Turned wood", "3 bears: pastel, polka-dot and natural wood", "Wipe with a dry cloth"]),
    ("teddy-stacker", "Teddy bear stacking toy", "toys", "channapatna", "channapatna", 399, None,
     ["teddy-stacker"], 18,
     "Six chunky rings stacked under a smiling teddy head. A first sorting toy that also stands on "
     "a shelf as decor.",
     ["Turned wood, lacquer finish", "6 rings and a teddy head", "About 18 cm tall", TOY_CARE]),
    ("pen-stand", "Lacquered pen stand, diamond pattern", "decor", "channapatna", "channapatna", 299, 349,
     ["pen-stand"], 30,
     "A deep red cylinder with a hand-painted diamond band, sized for pens, brushes and pencils on a "
     "desk.",
     ["Turned wood, lacquer finish", "Hand-painted band", "About 11 cm tall"]),
    ("water-carrier-doll", "Water carrier doll", "decor", "channapatna", "channapatna", 699, None,
     ["water-carrier-doll"], 12,
     "A village woman carrying a pot on her head and another at her hip, painted in green, pink and "
     "red. Each face is painted by hand, so no two are quite alike.",
     ["Turned and carved wood", "Hand-painted face and sari", "About 25 cm tall"]),
    ("nesting-doll", "Red nesting doll", "toys", "channapatna", "channapatna", 549, 649,
     ["nesting-doll"], 15,
     "A rounded doll in a red polka-dot sari and green blouse that opens to reveal smaller dolls "
     "inside.",
     ["Turned wood, lacquer finish", "Opens into nested dolls", "About 15 cm tall", TOY_CARE]),
    ("gift-set-five", "Channapatna gift set of five", "toys", "channapatna", "channapatna", 1899, 2195,
     ["gift-set-five", "stacking-rings", "teddy-stacker", "pen-stand", "water-carrier-doll", "nesting-doll"], 8,
     "The ring tower, teddy stacker, pen stand, water carrier doll and red nesting doll together in "
     "one box. A ready gift for a child's room or a desk.",
     ["5 pieces in one box", "Turned wood, lacquer finish", "Saves Rs 496 against buying each piece"]),
    ("village-figurines", "Village life figurine set", "decor", "channapatna", "channapatna", 2499, None,
     ["village-figurines", "raja-figurine"], 6,
     "Eleven painted figures from village life: water carriers, a farmer, a dancer, a couple in "
     "festive dress and a king with a sunburst crown. Each is turned, carved and painted by hand.",
     ["11 hand-painted figures", "Heights from 8 to 22 cm", "Display piece, not a toy"]),
    ("raja-figurine", "Raja figurine with sunburst crown", "decor", "channapatna", "channapatna", 899, None,
     ["raja-figurine"], 10,
     "A king in a yellow pleated robe and a red and green sunburst crown, with a painted moustache "
     "and a firm stance.",
     ["Carved and painted wood", "About 22 cm tall", "Display piece, not a toy"]),
    ("toy-train", "Smiling engine pull toy", "toys", "channapatna", "channapatna", 799, 899,
     ["toy-train"], 14,
     "A red and natural-wood engine with a painted face and four wheels that roll smoothly on floors "
     "and rugs.",
     ["Turned wood, lacquer finish", "Free-rolling wheels", TOY_CARE]),
    ("toy-tractor", "Red jeep", "toys", "channapatna", "channapatna", 649, None,
     ["toy-tractor"], 16,
     "An open jeep in lacquered red with natural-wood wheels and a steering column.",
     ["Turned wood, lacquer finish", "Free-rolling wheels", TOY_CARE]),
    ("spinning-top", "Spinning top (buguri)", "toys", "channapatna", "channapatna", 149, None,
     ["spinning-top"], 40,
     "The classic hand-spun top in red and green lacquer, balanced to spin long on a flat floor.",
     ["Turned wood, lacquer finish", "Hand-spun", TOY_CARE]),
    ("racing-car", "Racing car", "toys", "channapatna", "channapatna", 349, None,
     ["racing-car"], 22,
     "A long red racer with a yellow driver and four natural-wood wheels.",
     ["Turned wood, lacquer finish", "Free-rolling wheels", TOY_CARE]),
    ("duck-pull-toy", "Duck pull-along toy", "toys", "channapatna", "channapatna", 549, None,
     ["duck-pull-toy"], 12,
     "A natural-wood duck on red wheels with an orange ball for a head. It waddles when pulled.",
     ["Turned wood, lacquer finish", "Pull cord included", TOY_CARE]),
    ("covered-wagon", "Canopy tractor", "toys", "channapatna", "channapatna", 849, 949,
     ["covered-wagon"], 9,
     "A tractor with a green arched canopy, red bonnet and large natural-wood wheels.",
     ["Turned wood, lacquer finish", "Free-rolling wheels", TOY_CARE]),
    ("bride-groom-dolls", "Bride and groom doll pair", "decor", "channapatna", "channapatna", 999, None,
     ["bride-groom-dolls"], 10,
     "A groom in a black coat and white turban and a bride in a red sari, painted by hand. A gift for "
     "weddings and housewarmings.",
     ["Pair of 2 figures", "Carved and painted wood", "About 20 cm tall"]),
    ("classic-toy-box", "Classic Channapatna toy box", "toys", "channapatna", "channapatna", 2999, 3499,
     ["classic-toy-box", "toy-train", "toy-tractor", "racing-car", "duck-pull-toy", "covered-wagon"], 5,
     "Fourteen pieces in one collection: ring towers, dolls, the engine, jeep, racing car, duck, "
     "spinning top, ball and canopy tractor.",
     ["14 pieces", "Turned wood, lacquer finish", TOY_CARE]),
    ("ilkal-green-red", "Ilkal cotton-silk saree, green with red pallu", "sarees", "ilkal", "ilkal", 2850, None,
     ["ilkal-green-red"], 7,
     "A green body with a deep red pallu and border woven with gold and orange bands, from the Ilkal "
     "handloom cluster.",
     ["Handloom", "Cotton-silk", "About 5.5 m with blouse piece", "Dry clean recommended"]),
    ("ilkal-blue-green", "Ilkal saree, blue with bottle-green border", "sarees", "ilkal", "ilkal", 3450, 3950,
     ["ilkal-blue-green"], 5,
     "A bright blue body with fine woven dots and a bottle-green pallu with temple-border triangles.",
     ["Handloom", "About 5.5 m with blouse piece", "Dry clean recommended"]),
]
