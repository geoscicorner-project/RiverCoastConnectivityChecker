# Contributing

Thank you for your interest in contributing to River-Coast Connectivity Checker.

## Before opening an issue

- Search existing issues to avoid duplicates.
- Include your QGIS version, operating system, and GDAL version when reporting a problem.
- Describe the input format, geometry type, CRS, and approximate feature count.
- Include a minimal reproducible example where possible. Do not upload confidential or restricted geospatial data.

## Development guidelines

- Keep all code comments, user-facing messages, and documentation in English.
- Do not modify source layers or source geometries.
- Preserve the documented connectivity rules:
  - river connectivity is endpoint-to-endpoint or endpoint-to-interior;
  - interior-to-interior crossings alone do not establish connectivity;
  - a component is valid when it reaches or intersects the coastline within tolerance.
- Ensure processing geometries use a suitable metric CRS.
- Ensure output river layers use the river input CRS, or the user-assigned CRS when the source CRS is undefined.
- Avoid adding third-party dependencies unless necessary and documented.
- Keep the plugin compatible with the minimum QGIS version declared in `metadata.txt`.

## Validation checklist

Before submitting a pull request, test at least:

1. Endpoint-to-endpoint river connection.
2. Endpoint-to-interior river connection.
3. Interior-to-interior crossing without endpoint contact.
4. River component touching the coastline.
5. River component not touching the coastline.
6. Multipart river geometries.
7. Geographic CRS with automatic UTM processing.
8. Undefined CRS with manual CRS assignment.
9. Different river and coastline source CRSs.
10. Shapefile, GeoPackage, File Geodatabase, and loaded project layers where available.

Run a syntax check on all Python files:

```bash
python -m compileall -q .
```

## Pull requests

- Use a descriptive title.
- Explain the problem and the proposed change.
- List the QGIS versions and data formats tested.
- Include screenshots for user-interface changes when useful.
