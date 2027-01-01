"""A tiny made-up shop for the tests, in the same form as the real file."""

HEADER = ["product_id", "product_name", "product_class", "category hierarchy", "product_description",
          "product_features", "rating_count", "average_rating", "review_count"]

ROWS = [
    ["1", "bamboo laundry hamper", "Hampers & Baskets", "Storage & Organization / Laundry",
     "keeps dirty clothes out of sight", "color : brown|lid : yes|wheels : no", "12.0", "4.5", "10.0"],
    ["2", "bread basket", "Serving Dishes & Platters", "Kitchen & Tabletop / Serving",
     "a small basket for the breakfast table", "color : brown|height:9.5", "3.0", "4.0", "3.0"],
    ["3", "oak dining chair", "Dining Chairs", "Furniture / Kitchen & Dining Furniture",
     "a solid chair", "material : oak|upholstered : no", "40.0", "4.8", "31.0"],
    ["4", "oak dining table", "Dining Tables", "Furniture / Kitchen & Dining Furniture",
     "a table for six people , goes well with every chair", "material : oak", "8.0", "4.1", "6.0"],
    ["5", "reading frog garden statue", "Garden Statues", "Outdoor / Garden",
     "a frog with a book", "", "", "", ""],
    ["6", "floor lamp", "Floor Lamps", "Lighting / Table & Floor Lamps",
     "warm white light beside your armchair", "dimmable : yes", "5.0", "4.4", "5.0"],
    ["7", "48 '' wall décor", "", "", "", "", "", "", ""],
    ["8", "tv stand", "TV Stands|Sideboards", "Furniture / Living Room Furniture",
     "", "drawers : yes", "1.0", "2.0", "1.0"],
]


def write(path):
    path.write_text("\n".join("\t".join(row) for row in [HEADER, *ROWS]) + "\n", encoding="utf-8")
    return path
