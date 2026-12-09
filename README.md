# River-Coast Connectivity Checker

A QGIS plugin that checks whether every connected river network reaches or intersects a coastline.

**Author:** GeosciCorner-Project  
**Contact:** geoscicorner@gmail.com  
**Repository:** https://github.com/geoscicorner-project/RiverCoastConnectivityChecker

## Features

- Select river and coastline line layers from the current QGIS project.
- Load line data from Shapefile, GeoPackage, or ESRI File Geodatabase.
- Build river network connected components using endpoint-to-feature connectivity.
- Accept endpoint-to-endpoint and endpoint-to-interior connections.
- Classify a component as valid when any river feature in that component touches or intersects the coastline.
- Configure topology tolerance (default: `0.001` metres).
- Assign a CRS when an input layer has an undefined CRS.
- Automatically use a suitable UTM processing CRS when the river input CRS is geographic or uses non-metre units.
- Transform temporary processing geometries without modifying source data.
- Create temporary memory outputs in the river input CRS.

## Connectivity rules

### River-to-river connectivity

Two river features belong to the same connected component when an endpoint of either feature is within the configured tolerance of any part of the other feature.

This includes:
- endpoint-to-endpoint connections;
- endpoint-to-interior connections.

An interior-to-interior crossing by itself does **not** establish connectivity.

### River-to-coast connectivity

A connected component is classified as **VALID** when at least one river feature in that component touches or intersects the coastline within the configured tolerance. Otherwise, the component is classified as **INVALID**.

## Inputs

The plugin accepts:
- line layers already loaded in QGIS;
- Shapefile (`.shp`);
- GeoPackage (`.gpkg`);
- ESRI File Geodatabase (`.gdb`).

For a File Geodatabase, use **Browse GDB...** and select the `.gdb` directory. File Geodatabase access depends on the GDAL/OGR drivers included in the QGIS installation.

## Coordinate reference system handling

1. The plugin reads the CRS assigned to each input layer.
2. If a layer CRS is undefined, select the correct CRS in the plugin's CRS selector. Assigning a CRS does not reproject or alter the source data.
3. The plugin chooses a metric processing CRS. A projected CRS with metre units is used directly. Geographic or non-metre river data are processed in an automatically selected UTM CRS.
4. Coastline geometries are transformed to the same processing CRS.
5. Output river geometries are created in the river input CRS (or the CRS manually assigned in the plugin when the river layer has no defined CRS).

**UTM zone note:** the current implementation selects the UTM zone from the centre of the river layer extent. Datasets spanning multiple UTM zones should be reviewed to confirm that this processing CRS is appropriate.

## Outputs

The plugin adds three temporary memory layers to the current QGIS project:

| Output layer | Description |
|---|---|
| `Valid River` | River features belonging to components connected to the coastline |
| `Invalid River` | River features belonging to components not connected to the coastline |
| `Component Summary` | One record per connected component, including feature count and validity status |

The source layers are not edited. Temporary memory outputs are not automatically saved to disk.

## Requirements

- QGIS 3.28 or later
- GDAL/OGR support for the selected vector format
- No additional Python packages are required beyond the QGIS Python environment

## Installation

### Install from ZIP

1. Download the latest plugin ZIP from the [GitHub Releases](https://github.com/geoscicorner-project/RiverCoastConnectivityChecker/releases) page.
2. In QGIS, open **Plugins → Manage and Install Plugins → Install from ZIP**.
3. Select the downloaded ZIP file.
4. Enable **River-Coast Connectivity Checker** in the Plugin Manager.

### Install from source

1. Download or clone this repository.
2. Copy the `RiverCoastConnectivityChecker` plugin folder into the active QGIS profile's `python/plugins` directory.
3. Restart QGIS or refresh the plugin list.
4. Enable the plugin in **Plugins → Manage and Install Plugins**.

## Usage

1. Load the river and coastline line layers into QGIS, or browse to supported vector datasets.
2. Select the river layer and coastline layer.
3. If either layer has an undefined CRS, assign its correct CRS using the CRS selector.
4. Set the topology tolerance. The default is `0.001` metres.
5. Click **Run Connectivity Check**.
6. Review the `Valid River`, `Invalid River`, and `Component Summary` memory layers.

## Development

The main plugin entry point is `__init__.py`. The user interface and connectivity workflow are implemented in `river_coast_connectivity_checker.py`.

Before submitting changes:
- keep all user-facing text and project documentation in English;
- preserve the source data (do not edit input geometries);
- verify CRS transformation and output CRS behavior;
- test endpoint-to-endpoint, endpoint-to-interior, coastline contact, disconnected components, and multipart lines;
- run a Python syntax check.

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance and [CHANGELOG.md](CHANGELOG.md) for version history.

## License

This project is distributed under the GNU General Public License v2.0 or later. See [LICENSE](LICENSE).
