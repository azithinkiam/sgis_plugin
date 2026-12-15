import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

try:
    from qgis.core import QgsApplication
except ImportError:
    QgsApplication = None
else:
    from qgis.PyQt import uic
    from qgis.PyQt.QtCore import Qt
    from qgis.PyQt.QtGui import QImage, QPainter
    from qgis.PyQt.QtWidgets import QTableWidget, QTableWidgetItem, QWidget
    from qgis.core import Qgis, QgsCoordinateReferenceSystem, QgsFeature, QgsGeometry, QgsProject, QgsRectangle, QgsVectorLayer
    from qgis.gui import QgsMapCanvas
    from sgis_plugin.gui.form_initializers.sgis_job_form import JobFormController, PreviewLabel


@unittest.skipIf(QgsApplication is None, 'QGIS Python is unavailable')
class AbutterPreviewQgisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QgsApplication.instance() or QgsApplication([], True)
        cls.app.initQgis()

    def setUp(self):
        self.project = QgsProject.instance()
        self.parcels = QgsVectorLayer('Polygon?crs=EPSG:26919&field=map_bk_lot:string', 'parcels', 'memory')
        self.roads = QgsVectorLayer('LineString?crs=EPSG:26919&field=ST_FULLNAME:string', 'Maine NG911 Roads', 'memory')
        for layer in (self.parcels, self.roads):
            self.project.addMapLayer(layer, False)
        self.layer_ids = [self.parcels.id(), self.roads.id()]
        self.canvas = QgsMapCanvas()
        self.canvas.resize(800, 300)
        self.controller = object.__new__(JobFormController)
        self.controller.abutter_canvas = self.canvas
        self.controller._preview_sources = None
        self.controller._preview_layers = []
        self.controller.dialog = Mock()
        self.hint = self.controller.dialog.findChild.return_value

    def tearDown(self):
        self.canvas.setLayers([])
        self.canvas.close()
        for layer_id in self.layer_ids:
            if self.project.mapLayer(layer_id):
                self.project.removeMapLayer(layer_id)

    def test_context_is_styled_on_clones_and_reused(self):
        original = self.parcels.renderer().symbol().dump()
        self.controller._configure_preview_layers()
        roads, parcels = self.controller._preview_layers
        self.assertIsNot(roads, self.roads)
        self.assertIsNot(parcels, self.parcels)
        self.assertEqual(self.parcels.renderer().symbol().dump(), original)
        self.assertFalse(parcels.labelsEnabled())
        self.assertEqual(parcels.renderer().symbol().symbolLayer(0).color().alpha(), 0)
        self.assertTrue(roads.labelsEnabled())
        self.assertEqual(roads.labeling().settings().fieldName, 'ST_FULLNAME')
        self.assertEqual(roads.labeling().settings().placement, Qgis.LabelPlacement.Line)
        self.assertEqual(self.canvas.layers(), [roads, parcels])
        self.controller._configure_preview_layers()
        self.assertIs(self.controller._preview_layers[1], parcels)
        self.project.removeMapLayer(self.roads.id())
        self.controller._configure_preview_layers()
        self.assertEqual(len(self.controller._preview_layers), 1)

    def test_missing_parcels_is_explained(self):
        self.project.removeMapLayer(self.parcels.id())
        self.controller._configure_preview_layers()
        self.assertIn('Load a valid parcels layer', self.hint.setText.call_args.args[0])

    def test_unavailable_road_context_keeps_parcels(self):
        create = JobFormController._preview_context_layer
        def make_layer(source, kind):
            if kind == 'roads':
                raise RuntimeError('Road context unavailable')
            return create(source, kind)
        with patch.object(JobFormController, '_preview_context_layer', side_effect=make_layer):
            self.controller._configure_preview_layers()
        self.assertEqual(len(self.controller._preview_layers), 1)
        self.assertEqual(self.controller._preview_layers[0].name(), 'parcels')
        self.assertIn('Road context unavailable', self.hint.setText.call_args.args[0])
        self.assertIsNone(self.controller._preview_sources)

    def test_qgis_loads_job_form_preview_controls(self):
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'sgis_plugin', 'gui', 'forms', 'jobs_custom.ui')
        form = uic.loadUi(path)
        self.addCleanup(form.close)
        self.assertIsNotNone(form.findChild(QWidget, 'abutter_preview_canvas'))
        self.assertIsNotNone(form.findChild(QTableWidget, 'job_abutters_table'))

    def test_label_tracks_map_and_clears(self):
        self.canvas.setDestinationCrs(self.parcels.crs())
        self.canvas.setExtent(QgsRectangle(0, 0, 100, 100))
        label = PreviewLabel(self.canvas, '#3fb950')
        geometry = QgsGeometry.fromWkt('POLYGON ((10 10, 30 10, 30 30, 10 30, 10 10))')
        label.set_content(geometry, 'SUBJECT\nLot 14')
        self.assertTrue(label.isVisible())
        self.assertEqual(label.text, 'SUBJECT\nLot 14')
        image = QImage(200, 70, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.translate(100, 35)
        label.paint(painter, None)
        painter.end()
        self.assertTrue(any(image.pixelColor(x, y).alpha() for x in range(image.width()) for y in range(image.height())))
        previous = label.pos()
        self.canvas.setExtent(QgsRectangle(0, 0, 200, 200))
        self.app.processEvents()
        self.assertNotEqual(label.pos(), previous)
        label.set_content(None, '')
        self.assertFalse(label.isVisible())

    def test_preview_highlights_subject_and_selected_abutter(self):
        jobs = QgsVectorLayer('Polygon?crs=EPSG:26919&field=map_bk_lot:string&field=job_number:string', 'jobs', 'memory')
        subject = QgsFeature(jobs.fields())
        subject.setAttributes(['Lot 14', '1042'])
        subject.setGeometry(QgsGeometry.fromWkt('POLYGON ((10 10, 30 10, 30 30, 10 30, 10 10))'))
        abutter = QgsGeometry.fromWkt('POLYGON ((30 10, 50 10, 50 30, 30 30, 30 10))')
        controller = self.controller
        controller.layer = jobs
        controller.form = Mock()
        controller.form.currentFormFeature.return_value = subject
        controller.abutters_table = QTableWidget(1, 1)
        item = QTableWidgetItem('Lot 15')
        item.setData(Qt.ItemDataRole.UserRole, 17)
        controller.abutters_table.setItem(0, 0, item)
        controller._abutter_geoms = {17: abutter}
        controller._abutter_labels = {17: 'SELECTED ABUTTER\nDoe'}
        controller._subject_band = controller._abutter_band = None
        controller._subject_label = controller._abutter_label = None
        controller._preview_decorations = None
        self.canvas.show()
        controller.setup_abutter_preview_canvas()
        self.app.processEvents()
        self.assertEqual(controller._subject_label.text, 'SUBJECT\n1042')
        self.assertFalse(controller._abutter_label.isVisible())
        controller.abutters_table.setCurrentCell(0, 0)
        controller.abutter_selection_changed()
        self.app.processEvents()
        self.assertEqual(controller._abutter_label.text, 'SELECTED ABUTTER\nDoe')
        self.assertTrue(controller._abutter_label.isVisible())
        self.assertFalse(controller._abutter_band.asGeometry().isEmpty())
        length, pixels = controller._preview_decorations.scale_bar()
        self.assertAlmostEqual(length, pixels * self.canvas.mapUnitsPerPixel() * 3.280839895, places=5)
        self.canvas.setDestinationCrs(QgsCoordinateReferenceSystem('EPSG:4326'))
        self.assertIsNone(controller._preview_decorations.scale_bar())
        controller.abutters_table.setCurrentCell(-1, -1)
        controller.abutter_selection_changed()
        self.assertFalse(controller._abutter_label.isVisible())
        controller.abutters_table.close()


if __name__ == '__main__':
    unittest.main()
