# Bangladesh River Network Map

Python script that maps the river network of Bangladesh, with line width and colour scaled by long-term average discharge. The style is inspired by the "Free Flowing Rivers" map (Grill et al., 2019).

## River size classes

| Class | Average discharge (m³/s) |
|---|---|
| Small | < 10 |
| Medium | 10–100 |
| Large | 100–1,000 |
| Very Large | ≥ 1,000 |

Streams below 0.5 m³/s are left out for a cleaner map. Change `MIN_DISCHARGE` in the script to adjust this.

## Requirements

Python 3 with GeoPandas 1.0 or later, and Matplotlib:

```
conda install -c conda-forge "geopandas>=1.0" matplotlib
```

## How to run

1. Download the Bangladesh shapefile from [GADM 4.1](https://gadm.org) and put the `gadm41_BGD_0.*` files (`.shp`, `.shx`, `.dbf`, `.prj`) in a folder named `data/` next to the script.
2. Run the script in Spyder (F5) or from a terminal:

```
python bangladesh_river_network.py
```

The first run downloads the HydroRIVERS Asia file (about 91 MB), cuts out Bangladesh and saves it in `data/`. Later runs reuse that file. If the download fails, the script prints the link and where to save the file.

## Output

Saved in `outputs/`:

- `Bangladesh_river_network.png` (600 dpi)
- `Bangladesh_river_network.pdf`

## Data sources

The data are not included in this repository. Each dataset has its own licence terms.

- **Rivers:** HydroRIVERS v1.0, [HydroSHEDS](https://www.hydrosheds.org/products/hydrorivers)
- **Boundary:** [GADM 4.1](https://gadm.org)

## References

- Lehner, B., & Grill, G. (2013). Global river hydrography and network routing: baseline data and new approaches to study the world's large river systems. *Hydrological Processes*, 27(15), 2171–2186. https://doi.org/10.1002/hyp.9740
- Grill, G., et al. (2019). Mapping the world's free-flowing rivers. *Nature*, 569, 215–221. https://doi.org/10.1038/s41586-019-1111-9

## Author

Iftakhar Ahmed, University of Dhaka, Bangladesh. ORCID: [0009-0005-2183-0075](https://orcid.org/0009-0005-2183-0075)
