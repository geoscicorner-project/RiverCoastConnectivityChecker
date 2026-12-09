from qgis.PyQt.QtWidgets import (
    QAction, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QFileDialog, QMessageBox, QGroupBox, QDoubleSpinBox,
    QProgressBar
)
from qgis.core import (
    QgsProject, QgsVectorLayer, QgsWkbTypes, QgsFeature, QgsGeometry,
    QgsSpatialIndex, QgsField, QgsProviderRegistry, QgsCoordinateReferenceSystem,
    QgsCoordinateTransform, QgsPointXY, QgsUnitTypes, QgsRectangle
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QIcon
from qgis.gui import QgsProjectionSelectionWidget
import os


class RiverCoastConnectivityChecker:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None
        self.river_sources = []
        self.coast_sources = []
        self._source_read_errors = []

    def initGui(self):
        icon_path = os.path.join(os.path.dirname(__file__), "icon.svg")
        self.action = QAction(QIcon(icon_path), "River-Coast Connectivity Checker", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addPluginToMenu("&River-Coast Connectivity Checker", self.action)
        self.iface.addToolBarIcon(self.action)

    def unload(self):
        if self.action:
            self.iface.removePluginMenu("&River-Coast Connectivity Checker", self.action)
            self.iface.removeToolBarIcon(self.action)

    def run(self):
        self.dialog = QDialog(self.iface.mainWindow())
        self.dialog.setWindowTitle("River-Coast Connectivity Checker")
        self.dialog.setMinimumWidth(510)
        layout = QVBoxLayout(self.dialog)

        info = QLabel(
            "Checks river network connectivity and verifies whether every connected "
            "component reaches or intersects the coastline."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        river_group = QGroupBox("Input River Layer")
        river_layout = QHBoxLayout(river_group)
        self.river_combo = QComboBox()
        self.river_combo.setMinimumWidth(330)
        self.river_browse = QPushButton("Browse File...")
        self.river_browse.clicked.connect(lambda: self._browse("river", "file"))
        self.river_gdb_browse = QPushButton("Browse GDB...")
        self.river_gdb_browse.clicked.connect(lambda: self._browse("river", "gdb"))
        river_layout.addWidget(self.river_combo, 1)
        river_layout.addWidget(self.river_browse)
        river_layout.addWidget(self.river_gdb_browse)
        layout.addWidget(river_group)

        coast_group = QGroupBox("Input Coastline Layer")
        coast_layout = QHBoxLayout(coast_group)
        self.coast_combo = QComboBox()
        self.coast_combo.setMinimumWidth(330)
        self.coast_browse = QPushButton("Browse File...")
        self.coast_browse.clicked.connect(lambda: self._browse("coast", "file"))
        self.coast_gdb_browse = QPushButton("Browse GDB...")
        self.coast_gdb_browse.clicked.connect(lambda: self._browse("coast", "gdb"))
        coast_layout.addWidget(self.coast_combo, 1)
        coast_layout.addWidget(self.coast_browse)
        coast_layout.addWidget(self.coast_gdb_browse)
        layout.addWidget(coast_group)

        crs_group = QGroupBox("Coordinate Reference Systems")
        crs_layout = QVBoxLayout(crs_group)
        crs_layout.addWidget(QLabel("River CRS (used only when the layer CRS is undefined):"))
        self.river_crs_widget = QgsProjectionSelectionWidget()
        crs_layout.addWidget(self.river_crs_widget)
        crs_layout.addWidget(QLabel("Coastline CRS (used only when the layer CRS is undefined):"))
        self.coast_crs_widget = QgsProjectionSelectionWidget()
        crs_layout.addWidget(self.coast_crs_widget)
        layout.addWidget(crs_group)

        self.river_combo.currentIndexChanged.connect(self._sync_crs_widgets)
        self.coast_combo.currentIndexChanged.connect(self._sync_crs_widgets)

        settings = QGroupBox("Topology Settings")
        settings_layout = QHBoxLayout(settings)
        settings_layout.addWidget(QLabel("Tolerance (meters):"))
        self.tolerance = QDoubleSpinBox()
        self.tolerance.setDecimals(6)
        self.tolerance.setRange(0.000001, 1000.0)
        self.tolerance.setValue(0.001)
        self.tolerance.setSingleStep(0.001)
        settings_layout.addWidget(self.tolerance)
        settings_layout.addStretch()
        layout.addWidget(settings)

        note = QLabel(
            "Input layers must use the same projected CRS with metre units. "
            "Source geometries are not modified. Results are created as temporary memory layers."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #666;")
        layout.addWidget(note)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.run_button = QPushButton("Run Connectivity Check")
        self.run_button.clicked.connect(self._execute)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.dialog.reject)
        buttons.addWidget(self.run_button)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        self._refresh_layer_combos()
        self._sync_crs_widgets()
        self.dialog.exec_()

    def _refresh_layer_combos(self):
        self.river_combo.clear()
        self.coast_combo.clear()
        self.river_sources = []
        self.coast_sources = []
        self._source_read_errors = []
        layers = [
            lyr for lyr in QgsProject.instance().mapLayers().values()
            if isinstance(lyr, QgsVectorLayer) and lyr.isValid()
            and QgsWkbTypes.geometryType(lyr.wkbType()) == QgsWkbTypes.LineGeometry
        ]
        for lyr in layers:
            item = (lyr.name(), lyr)
            self.river_sources.append(item)
            self.coast_sources.append(item)
            self.river_combo.addItem(lyr.name(), lyr)
            self.coast_combo.addItem(lyr.name(), lyr)

    def _sync_crs_widgets(self, *args):
        river = self._selected_layer(self.river_combo)
        coast = self._selected_layer(self.coast_combo)
        if river and river.crs().isValid():
            self.river_crs_widget.setCrs(river.crs())
            self.river_crs_widget.setEnabled(False)
        else:
            self.river_crs_widget.setEnabled(True)
            if not self.river_crs_widget.crs().isValid():
                project_crs = QgsProject.instance().crs()
                if project_crs.isValid():
                    self.river_crs_widget.setCrs(project_crs)
        if coast and coast.crs().isValid():
            self.coast_crs_widget.setCrs(coast.crs())
            self.coast_crs_widget.setEnabled(False)
        else:
            self.coast_crs_widget.setEnabled(True)
            if not self.coast_crs_widget.crs().isValid():
                project_crs = QgsProject.instance().crs()
                if project_crs.isValid():
                    self.coast_crs_widget.setCrs(project_crs)

    def _browse(self, role, source_type="file"):
        if source_type == "gdb":
            path = QFileDialog.getExistingDirectory(
                self.dialog,
                "Select File Geodatabase (.gdb) folder",
                ""
            )
            if path and not path.lower().endswith(".gdb"):
                QMessageBox.warning(
                    self.dialog, "Invalid File Geodatabase",
                    "Please select a folder whose name ends with .gdb."
                )
                return
        else:
            path = QFileDialog.getOpenFileName(
                self.dialog,
                "Select vector dataset",
                "",
                "Vector data (*.shp *.gpkg);;Shapefile (*.shp);;GeoPackage (*.gpkg)"
            )[0]
        if not path:
            return

        layers = self._layers_from_path(path)
        if not layers:
            QMessageBox.warning(
                self.dialog, "No readable layers",
                "No readable vector layers were found in the selected source. "
                "For a File Geodatabase, select the .gdb folder itself."
                + (
                    "\\n\\nDetails:\\n" + "\\n".join(self._source_read_errors[:8])
                    if self._source_read_errors else ""
                )
            )
            return

        combo = self.river_combo if role == "river" else self.coast_combo
        added = 0
        for lyr in layers:
            if QgsWkbTypes.geometryType(lyr.wkbType()) != QgsWkbTypes.LineGeometry:
                continue
            combo.addItem(lyr.name(), lyr)
            combo.setCurrentIndex(combo.count() - 1)
            added += 1

        if added == 0:
            QMessageBox.warning(
                self.dialog, "No line layers",
                "The selected source contains no line geometry layers."
            )

    def _layers_from_path(self, path):
        result = []
        self._source_read_errors = []
        is_gdb = os.path.isdir(path) and path.lower().endswith(".gdb")
        is_gpkg = os.path.isfile(path) and path.lower().endswith(".gpkg")

        if is_gdb or is_gpkg:
            try:
                details = QgsProviderRegistry.instance().querySublayers(path)
            except Exception:
                details = []

            for detail in details:
                try:
                    uri = detail.uri()
                    name = detail.name()
                    provider = detail.providerKey() or "ogr"
                    layer = QgsVectorLayer(uri, name, provider)
                    if not layer.isValid() and is_gdb:
                        # OGR FileGDB URI fallback for provider versions that return
                        # a dataset URI without an explicit feature class.
                        fallback_uri = "{}|layername={}".format(path, name)
                        layer = QgsVectorLayer(fallback_uri, name, "ogr")
                    if layer.isValid():
                        result.append(layer)
                except Exception as error:
                    self._source_read_errors.append(
                        "Could not read sublayer '{}': {}".format(
                            getattr(detail, "name", lambda: "unknown")(),
                            error
                        )
                    )

            # Some QGIS/OGR builds return no sublayer details for a GDB.
            # Try opening the dataset as an OGR source as a final fallback.
            if is_gdb and not result:
                fallback = QgsVectorLayer(path, os.path.basename(path), "ogr")
                if fallback.isValid():
                    result.append(fallback)
            return result

        if path.lower().endswith(".shp"):
            layer = QgsVectorLayer(
                path, os.path.splitext(os.path.basename(path))[0], "ogr"
            )
            if layer.isValid():
                result.append(layer)
        return result

    def _selected_layer(self, combo):
        layer = combo.currentData()
        if isinstance(layer, QgsVectorLayer) and layer.isValid():
            return layer
        return None

    def _execute(self):
        river = self._selected_layer(self.river_combo)
        coast = self._selected_layer(self.coast_combo)
        if not river or not coast:
            QMessageBox.warning(self.dialog, "Missing input", "Select a river layer and a coastline layer.")
            return
        if river.id() == coast.id():
            QMessageBox.warning(self.dialog, "Invalid input", "The river and coastline layers must be different.")
            return
        if QgsWkbTypes.geometryType(river.wkbType()) != QgsWkbTypes.LineGeometry:
            QMessageBox.warning(self.dialog, "Invalid geometry", "The river layer must contain line geometry.")
            return
        if QgsWkbTypes.geometryType(coast.wkbType()) != QgsWkbTypes.LineGeometry:
            QMessageBox.warning(self.dialog, "Invalid geometry", "The coastline layer must contain line geometry.")
            return
        river_crs = river.crs() if river.crs().isValid() else self.river_crs_widget.crs()
        coast_crs = coast.crs() if coast.crs().isValid() else self.coast_crs_widget.crs()
        if not river_crs.isValid() or not coast_crs.isValid():
            QMessageBox.warning(
                self.dialog, "CRS not defined",
                "Please select a valid CRS for each layer whose CRS is undefined."
            )
            return

        self.run_button.setEnabled(False)
        try:
            tol = float(self.tolerance.value())
            processing_crs = self._processing_crs(river, river_crs)
            context = QgsProject.instance().transformContext()
            river_transform = QgsCoordinateTransform(river_crs, processing_crs, context)
            coast_transform = QgsCoordinateTransform(coast_crs, processing_crs, context)
            river_original = [f for f in river.getFeatures()]
            coast_original = [f for f in coast.getFeatures()]
            river_work = self._transformed_features(river_original, river_transform)
            coast_work = self._transformed_features(coast_original, coast_transform)
            result = self._check_network(river_work, coast_work, tol)
            result["features"] = river_original
            self._add_outputs(river, result, river_crs)
            QMessageBox.information(
                self.dialog, "Validation completed",
                "Connectivity check completed.\\n\\n"
                "Connected components: {components}\\n"
                "Valid components: {valid_components}\\n"
                "Invalid components: {invalid_components}\\n"
                "Valid river features: {valid_features}\\n"
                "Invalid river features: {invalid_features}".format(**result["stats"])
            )
        except Exception as exc:
            QMessageBox.critical(self.dialog, "Processing error", str(exc))
        finally:
            self.run_button.setEnabled(True)
            self.progress.setValue(100)

    def _processing_crs(self, river_layer, river_crs):
        """Return a metric processing CRS. Geographic inputs are projected to local UTM."""
        if (not river_crs.isGeographic()
                and river_crs.mapUnits() == QgsUnitTypes.DistanceMeters):
            return river_crs

        geographic = QgsCoordinateReferenceSystem("EPSG:4326")
        if not geographic.isValid():
            raise Exception("Could not initialize EPSG:4326 for UTM zone detection.")

        extent = river_layer.extent()
        if not extent.isEmpty():
            center = QgsPointXY((extent.xMinimum() + extent.xMaximum()) / 2.0,
                                (extent.yMinimum() + extent.yMaximum()) / 2.0)
            to_geo = QgsCoordinateTransform(river_crs, geographic,
                                            QgsProject.instance().transformContext())
            center = to_geo.transform(center)
        else:
            raise Exception("The river layer has an empty extent; the UTM zone cannot be determined.")

        lon = max(-180.0, min(180.0, center.x()))
        lat = center.y()
        zone = int((lon + 180.0) / 6.0) + 1
        zone = max(1, min(60, zone))
        epsg = (32600 if lat >= 0 else 32700) + zone
        utm = QgsCoordinateReferenceSystem("EPSG:{}".format(epsg))
        if not utm.isValid():
            raise Exception("Could not initialize the automatically selected UTM CRS (EPSG:{}).".format(epsg))
        return utm

    def _transformed_features(self, features, coordinate_transform):
        transformed = []
        for feature in features:
            copy_feature = QgsFeature(feature)
            geom = QgsGeometry(feature.geometry())
            if not geom.isNull() and not geom.isEmpty():
                result = geom.transform(coordinate_transform)
                if result != 0:
                    raise Exception("A feature could not be transformed to the processing CRS. Check the input CRS definitions and extents.")
                copy_feature.setGeometry(geom)
            transformed.append(copy_feature)
        return transformed

    def _check_network(self, features, coast_features, tolerance):
        features = [f for f in features if not f.geometry().isNull() and not f.geometry().isEmpty()]
        coast_features = [f for f in coast_features if not f.geometry().isNull() and not f.geometry().isEmpty()]
        if not features:
            raise Exception("The river layer contains no processable line geometries.")
        if not coast_features:
            raise Exception("The coastline layer contains no processable geometries.")

        geoms = {}
        endpoints = {}
        index = QgsSpatialIndex()
        feature_by_id = {}
        total = len(features)

        for i, feat in enumerate(features):
            geom = QgsGeometry(feat.geometry())
            geoms[feat.id()] = geom
            feature_by_id[feat.id()] = feat
            ends = self._endpoints(geom)
            endpoints[feat.id()] = ends
            idx_feat = QgsFeature()
            idx_feat.setId(feat.id())
            idx_feat.setGeometry(geom)
            index.addFeature(idx_feat)
            if i % max(1, total // 20) == 0:
                self.progress.setValue(int((i / max(1, total)) * 25))

        parent = {fid: fid for fid in geoms}
        rank = {fid: 0 for fid in geoms}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra == rb:
                return
            if rank[ra] < rank[rb]:
                parent[ra] = rb
            elif rank[ra] > rank[rb]:
                parent[rb] = ra
            else:
                parent[rb] = ra
                rank[ra] += 1

        # Connectivity rule: an endpoint of either feature may meet any part of the other feature.
        for i, fid in enumerate(geoms):
            geom = geoms[fid]
            for pt in endpoints[fid]:
                search_rect = pt.boundingBox()
                search_rect.grow(tolerance)
                for candidate_id in index.intersects(search_rect):
                    if candidate_id == fid or candidate_id not in geoms:
                        continue
                    if pt.distance(geoms[candidate_id]) <= tolerance:
                        union(fid, candidate_id)
            if i % max(1, total // 20) == 0:
                self.progress.setValue(25 + int((i / max(1, total)) * 45))

        components = {}
        for fid in geoms:
            root = find(fid)
            components.setdefault(root, []).append(fid)

        coast_index = QgsSpatialIndex()
        coast_geoms = {}
        for cf in coast_features:
            cg = QgsGeometry(cf.geometry())
            coast_geoms[cf.id()] = cg
            temp = QgsFeature()
            temp.setId(cf.id())
            temp.setGeometry(cg)
            coast_index.addFeature(temp)

        component_records = []
        valid_ids, invalid_ids = set(), set()
        component_assignment = {}
        comp_num = 0
        comp_count = len(components)

        for root, members in components.items():
            comp_num += 1
            reaches_coast = False
            for fid in members:
                rg = geoms[fid]
                rect = rg.boundingBox()
                rect.grow(tolerance)
                for coast_id in coast_index.intersects(rect):
                    cg = coast_geoms[coast_id]
                    if rg.intersects(cg) or rg.distance(cg) <= tolerance:
                        reaches_coast = True
                        break
                if reaches_coast:
                    break

            status = "VALID" if reaches_coast else "INVALID"
            target = valid_ids if reaches_coast else invalid_ids
            target.update(members)
            component_id = "CC-{0:06d}".format(comp_num)
            for member_id in members:
                component_assignment[member_id] = component_id
            component_records.append({
                "component_id": component_id,
                "feature_count": len(members),
                "coast_connected": "YES" if reaches_coast else "NO",
                "status": status
            })
            self.progress.setValue(70 + int((comp_num / max(1, comp_count)) * 25))

        return {
            "features": features,
            "valid_ids": valid_ids,
            "invalid_ids": invalid_ids,
            "components": component_records,
            "component_assignment": component_assignment,
            "stats": {
                "components": len(components),
                "valid_components": sum(1 for x in component_records if x["status"] == "VALID"),
                "invalid_components": sum(1 for x in component_records if x["status"] == "INVALID"),
                "valid_features": len(valid_ids),
                "invalid_features": len(invalid_ids)
            }
        }

    def _endpoints(self, geom):
        points = []
        if geom.isMultipart():
            parts = geom.asMultiPolyline()
            for line in parts:
                if line:
                    points.append(QgsGeometry.fromPointXY(line[0]))
                    if len(line) > 1:
                        points.append(QgsGeometry.fromPointXY(line[-1]))
        else:
            line = geom.asPolyline()
            if line:
                points.append(QgsGeometry.fromPointXY(line[0]))
                if len(line) > 1:
                    points.append(QgsGeometry.fromPointXY(line[-1]))
        return points

    def _add_outputs(self, source, result, output_crs):
        crs_authid = output_crs.authid() or output_crs.toWkt()
        geometry_name = QgsWkbTypes.displayString(source.wkbType())
        valid_layer = QgsVectorLayer("{}?crs={}".format(geometry_name, crs_authid), "Valid River", "memory")
        invalid_layer = QgsVectorLayer("{}?crs={}".format(geometry_name, crs_authid), "Invalid River", "memory")
        summary_layer = QgsVectorLayer("None", "Component Summary", "memory")

        fields = source.fields()
        extra_fields = [
            QgsField("COMP_ID", QVariant.String, len=20),
            QgsField("STATUS", QVariant.String, len=10)
        ]
        for layer in (valid_layer, invalid_layer):
            provider = layer.dataProvider()
            provider.addAttributes(list(fields) + extra_fields)
            layer.updateFields()

        assignment = result["component_assignment"]

        valid_feats, invalid_feats = [], []
        for feat in result["features"]:
            fid = feat.id()
            status = "VALID" if fid in result["valid_ids"] else "INVALID"
            comp_id = assignment.get(fid, "UNASSIGNED")
            out = QgsFeature(layer_fields := (valid_layer.fields() if status == "VALID" else invalid_layer.fields()))
            out.setGeometry(feat.geometry())
            out.setAttributes(feat.attributes() + [comp_id, status])
            (valid_feats if status == "VALID" else invalid_feats).append(out)

        valid_layer.dataProvider().addFeatures(valid_feats)
        invalid_layer.dataProvider().addFeatures(invalid_feats)
        valid_layer.updateExtents()
        invalid_layer.updateExtents()

        summary_layer.dataProvider().addAttributes([
            QgsField("COMP_ID", QVariant.String, len=20),
            QgsField("FEATURES", QVariant.Int),
            QgsField("COAST", QVariant.String, len=3),
            QgsField("STATUS", QVariant.String, len=10)
        ])
        summary_layer.updateFields()
        summary_features = []
        for rec in result["components"]:
            f = QgsFeature(summary_layer.fields())
            f.setAttributes([
                rec["component_id"], rec["feature_count"],
                rec["coast_connected"], rec["status"]
            ])
            summary_features.append(f)
        summary_layer.dataProvider().addFeatures(summary_features)

        project = QgsProject.instance()
        project.addMapLayer(valid_layer)
        project.addMapLayer(invalid_layer)
        project.addMapLayer(summary_layer)


