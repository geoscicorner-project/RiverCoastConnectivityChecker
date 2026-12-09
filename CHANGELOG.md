# Changelog

All notable changes to this project are documented in this file.

## [1.1.0] - 2026-12-09

### Added
- Automatic processing CRS selection for geographic or non-metre river data.
- CRS selectors for input layers with an undefined CRS.
- Temporary geometry transformation for metric topology processing.
- Output layers retain the river input CRS, or the CRS assigned by the user when the source CRS is undefined.
- Custom SVG plugin icon.

### Changed
- English user interface and documentation.
- Added explicit File Geodatabase browsing support.

### Notes
- UTM zone selection currently uses the centre of the river layer extent.
- Runtime testing in QGIS is still required for each supported data provider and representative datasets.

## [1.0.0] - Initial implementation

- Added connected-component analysis for river networks.
- Added endpoint-to-endpoint and endpoint-to-interior connectivity checks.
- Added coastline connectivity classification.
- Added temporary memory outputs for valid rivers, invalid rivers, and component summary.
