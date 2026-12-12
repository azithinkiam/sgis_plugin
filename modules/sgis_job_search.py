from qgis.PyQt.QtCore import QStringListModel, Qt
from qgis.PyQt.QtWidgets import (
    QComboBox, QCompleter, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QVBoxLayout,
)
from qgis.core import (
    Qgis, QgsExpression, QgsFeatureRequest, QgsMessageLog, QgsProject,
    QgsVariantUtils, QgsVectorLayer,
)


class JobSearchDialog(QDialog):
    def __init__(self, iface, jobs):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.jobs = jobs
        self.setWindowTitle('Search Jobs')
        self.setMinimumWidth(520)
        self.setStyleSheet('''
            QDialog { background: #202630; color: #e6edf3; }
            QLabel { color: #e6edf3; }
            QLabel#hint { color: #aab8c7; }
            QComboBox, QLineEdit {
                background: #303946; color: #f0f4f8; border: 1px solid #536274;
                border-radius: 5px; padding: 7px;
                selection-background-color: #337fc1;
            }
            QComboBox QAbstractItemView {
                background: #303946; color: #f0f4f8; selection-background-color: #337fc1;
            }
            QPushButton {
                background: #354354; color: #f0f4f8; border: 1px solid #536274;
                border-radius: 5px; padding: 7px 16px;
            }
            QPushButton:hover { background: #455970; }
            QPushButton#searchButton { background: #286da8; border-color: #3e8bcb; }
            QPushButton#searchButton:hover { background: #3585c5; }
        ''')

        layout = QVBoxLayout(self)
        title = QLabel('Find jobs')
        title.setStyleSheet('font-size: 19px; font-weight: bold;')
        layout.addWidget(title)
        hint = QLabel('Search a job field or a related contact field. Matching jobs will be selected.')
        hint.setObjectName('hint')
        hint.setWordWrap(True)
        layout.addWidget(hint)

        layout.addWidget(QLabel('Search field'))
        self.field = QComboBox()
        layout.addWidget(self.field)
        layout.addWidget(QLabel('Match'))
        self.match = QComboBox()
        self.match.addItem('Contains (not case-sensitive)', 'contains')
        self.match.addItem('Equals (not case-sensitive)', 'equals')
        layout.addWidget(self.match)
        layout.addWidget(QLabel('Value'))
        self.value = QLineEdit()
        self.value.setPlaceholderText('Enter a search value')
        layout.addWidget(self.value)
        self.model = QStringListModel(self)
        self.completer = QCompleter(self.model, self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.value.setCompleter(self.completer)
        self.status = QLabel('Suggestions show up to 1,000 values; searching checks all matching features.')
        self.status.setObjectName('hint')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        buttons = QHBoxLayout()
        self.search_button = QPushButton('Search')
        self.search_button.setObjectName('searchButton')
        self.search_button.clicked.connect(self.search)
        buttons.addWidget(self.search_button)
        self.zoom_button = QPushButton('Zoom to selection')
        self.zoom_button.clicked.connect(self.zoom_to_selection)
        buttons.addWidget(self.zoom_button)
        buttons.addStretch()
        close_button = QPushButton('Close')
        close_button.clicked.connect(self.close)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)
        self.value.returnPressed.connect(self.search)

        contacts = self.contacts_layer()
        self.require_field(jobs, 'job_id')
        self.require_field(contacts, 'contact_id')
        job_number = -1
        for layer, label in ((jobs, 'Job'), (contacts, 'Contact')):
            for field in layer.fields():
                alias = layer.attributeDisplayName(layer.fields().lookupField(field.name()))
                display = '{} ({})'.format(alias, field.name()) if alias and alias != field.name() else field.name()
                self.field.addItem('{} - {}'.format(label, display), (layer.id(), field.name()))
                if layer.id() == jobs.id() and field.name() == 'job_number':
                    job_number = self.field.count() - 1
        if job_number >= 0:
            self.field.setCurrentIndex(job_number)
        self.field.currentIndexChanged.connect(self.update_suggestions)
        self.update_suggestions()

    def contacts_layer(self):
        layers = QgsProject.instance().mapLayersByName('contacts')
        if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
            raise RuntimeError('Exactly one valid contacts layer is required for job searching.')
        return layers[0]

    def job_contacts_layer(self):
        layers = QgsProject.instance().mapLayersByName('job_contacts')
        if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
            raise RuntimeError('Exactly one valid job_contacts layer is required to search contact fields.')
        layer = layers[0]
        self.require_field(layer, 'job_id')
        self.require_field(layer, 'contact_id')
        return layer

    @staticmethod
    def require_field(layer, name):
        if layer.fields().lookupField(name) < 0:
            raise RuntimeError('The {} layer is missing the {} field.'.format(layer.name(), name))

    def selected_field(self):
        field_data = self.field.currentData()
        if not field_data:
            raise RuntimeError('Choose a search field.')
        layer_id, name = field_data
        layer = QgsProject.instance().mapLayer(layer_id)
        if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
            raise RuntimeError('The selected search layer is no longer available.')
        self.require_field(layer, name)
        return layer, name

    def update_suggestions(self, *args):
        if self.field.currentIndex() < 0:
            return
        try:
            layer, name = self.selected_field()
            values = layer.uniqueValues(layer.fields().lookupField(name), 1000)
            suggestions = sorted({str(value) for value in values if not QgsVariantUtils.isNull(value) and str(value)},
                                 key=str.casefold)
            self.model.setStringList(suggestions)
        except RuntimeError as error:
            self.model.setStringList([])
            QMessageBox.warning(self, 'Search Jobs', str(error))

    def search(self):
        value = self.value.text().strip()
        if not value:
            QMessageBox.warning(self, 'Search Jobs', 'Enter a value to search for.')
            return
        try:
            if QgsProject.instance().mapLayer(self.jobs.id()) != self.jobs or not self.jobs.isValid():
                raise RuntimeError('The jobs layer is no longer available.')
            layer, name = self.selected_field()
            expression_value = 'lower(to_string({}))'.format(QgsExpression.quotedColumnRef(name))
            needle = 'lower({})'.format(QgsExpression.quotedString(value))
            if self.match.currentData() == 'equals':
                expression_text = '{} = {}'.format(expression_value, needle)
            else:
                expression_text = 'strpos({}, {}) > 0'.format(expression_value, needle)
            expression = QgsExpression(expression_text)
            if expression.hasParserError():
                raise RuntimeError('Could not construct the search expression: ' + expression.parserErrorString())
            request = QgsFeatureRequest().setFilterExpression(expression_text)
            request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
            matches = layer.getFeatures(request)
            if layer.id() == self.jobs.id():
                job_ids = [feature.id() for feature in matches]
            else:
                self.require_field(layer, 'contact_id')
                links = self.job_contacts_layer()
                contact_ids = {str(feature['contact_id']) for feature in matches
                               if not QgsVariantUtils.isNull(feature['contact_id'])}
                link_request = QgsFeatureRequest()
                link_request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
                link_request.setSubsetOfAttributes(['contact_id', 'job_id'], links.fields())
                contact_job_ids = {str(link['job_id']) for link in links.getFeatures(link_request)
                                   if not QgsVariantUtils.isNull(link['contact_id'])
                                   and str(link['contact_id']) in contact_ids
                                   and not QgsVariantUtils.isNull(link['job_id'])}
                job_request = QgsFeatureRequest()
                job_request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
                job_request.setSubsetOfAttributes(['job_id'], self.jobs.fields())
                job_ids = [feature.id() for feature in self.jobs.getFeatures(job_request)
                           if not QgsVariantUtils.isNull(feature['job_id'])
                           and str(feature['job_id']) in contact_job_ids]
            self.iface.setActiveLayer(self.jobs)
            self.jobs.selectByIds(job_ids)
            self.status.setText('{} job(s) selected.'.format(len(job_ids)))
        except RuntimeError as error:
            QgsMessageLog.logMessage('Job search failed: {}'.format(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.critical(self, 'Search Jobs', str(error))

    def zoom_to_selection(self):
        if not self.jobs.selectedFeatureCount():
            QMessageBox.information(self, 'Search Jobs', 'No jobs are selected.')
            return
        self.iface.setActiveLayer(self.jobs)
        self.iface.mapCanvas().zoomToSelected(self.jobs)
        self.iface.mapCanvas().refresh()
