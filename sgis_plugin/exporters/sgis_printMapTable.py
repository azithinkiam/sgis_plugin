from ast import Pass, Return
import os
import datetime
import time
from contextlib import contextmanager
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsExpression,  QgsFeatureRequest
)
from openpyxl import load_workbook
from openpyxl.styles import Alignment
from win32com import client
from pywintypes import com_error
from pypdf import PdfWriter

from ..core.sgis_abutters import sgis_abutters
from ..core.sgis_utils import get_output_job, resetLegend, jobFolders
from ..core.sgis_relatedwork import sgis_jobRelatedWorkFinder, sgis_abutterRelatedWorkFinder
from ..gui.sgis_output_progress import output_progress, set_output_stage
from qgis.PyQt.QtWidgets import QMessageBox
from qgis.PyQt.QtCore import QCoreApplication, QTimer


class _ExcelSession:
    def __init__(self, iface):
        self.iface = iface
        self.excel = None
        self.busy = False
        self.timer = QTimer(QCoreApplication.instance())
        self.timer.setSingleShot(True)
        self.timer.setInterval(120000)
        self.timer.timeout.connect(self.close)
        QCoreApplication.instance().aboutToQuit.connect(self.close)

    def close(self):
        self.timer.stop()
        if self.excel is None:
            return
        start = time.perf_counter()
        try:
            self.excel.Quit()
        except com_error as error:
            message = 'Could not close the background Excel instance: {}'.format(error)
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
            self.iface.messageBar().pushCritical('Excel PDF Export', message)
        finally:
            self.excel = None
            QgsMessageLog.logMessage('Excel shutdown took {:.2f} seconds'.format(time.perf_counter() - start),
                                     'sGIS', level=Qgis.Info)


_excel_session = None


def close_excel_session():
    if _excel_session is not None:
        _excel_session.close()


class FeatureSelector:
    def __init__(self, layer):
        self.layer = layer

    def select_by_id(self, feature_id):
        self.layer.removeSelection()
        self.layer.selectByIds([feature_id])

class ExcelJobTableBuilder:
    def __init__(self, feat, jobNo, jobYear, year, key, jipath):
        self.feat = feat
        self.jobNo = jobNo
        self.jobYear = jobYear
        self.year = year
        self.key = key
        self.jipath = jipath
        self.wb = None
        self.ws = None
        self.related_work_geometry_cache = {}

    def safe(self, val, default=''):
        return default if str(val) == 'NULL' else val

    def load_template(self, template_file):
        from ..resource_paths import RESOURCES_ROOT

        fPath = os.path.join(RESOURCES_ROOT, template_file)
        self.wb = load_workbook(fPath)
        self.ws = self.wb['maptable']

    def fill_job_info(self):
        from .sgis_outputs import folder_face_details

        ws = self.ws
        feat = self.feat
        jobNo = self.jobNo
        key = self.key
        folder_name, _ = folder_face_details(feat)
        fields = ('town', 'county', 'state', 'rev_no', 'job_type', 'perimeter', 'area', 'lat_lon', 'zip', 'locus_addr')
        missing = [name for name in fields if feat.fields().lookupField(name) < 0]
        if missing:
            raise RuntimeError('The jobs layer is missing MapTable fields: {}. Apply the relevant job migrations and reload the layer fields.'.format(', '.join(missing)))

        ws['A1'] = folder_name
        ws['D2'] = self.safe(feat["town"], '').upper()
        ws['E2'] = self.safe(feat["county"], 'N/A')
        ws['F2'] = self.safe(feat["state"], '')
        ws['A3'] = f'Job#: {jobNo}'
        ws['B3'] = f'Rev#: {self.safe(feat["rev_no"], "")}'
        ws['C3'] = f'Type: {self.safe(feat["job_type"], "")}'
        ws['D3'] = f'Perimeter: {self.safe(feat["perimeter"], "")}'
        ws['E3'] = f'Area: {self.safe(feat["area"], "")}'
        ws['F3'] = f'Centroid: {self.safe(feat["lat_lon"], "")}'
        ws['D4'] = self.safe(feat["zip"], '')
        ws['A6'] = key
        ws['B6'] = self.safe(feat["locus_addr"], '')
        ws['E6'] = folder_name

    def fill_related_work(self, iface):
        jobFinder = sgis_jobRelatedWorkFinder(iface, self.related_work_geometry_cache)
        start = time.time()
        job_related_work = jobFinder.get_job_related_work()
        QgsMessageLog.logMessage(f"Job related work took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
        relW = ', '.join(job_related_work)
        ws = self.ws
        ws['B9'] = relW

        alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
        if len(relW) >= 115:
            ws.row_dimensions[9].height = 30
            ws.merge_cells(start_row=9, start_column=2, end_row=9, end_column=8)
            ws['B9'].alignment = alignment

    def fill_abutters(self, iface, jobNo):
        layer3 = QgsProject.instance().mapLayersByName('abutters')[0]
        expression = '"job_id" = {} OR ("job_id" IS NULL AND "referrerj" = {})'.format(
            QgsExpression.quotedValue(self.feat['job_id']), QgsExpression.quotedValue(jobNo))
        request = QgsFeatureRequest().setFilterExpression(expression)
        abutters = list(layer3.getFeatures(request))

        if not abutters:
            QgsMessageLog.logMessage('No abutters found for this MapTable.', 'sGIS', level=Qgis.Warning)
            return
       
        finder = sgis_abutterRelatedWorkFinder(iface, self.related_work_geometry_cache)
        import time
        start = time.time()
        try:
            abutter_related_work = finder.get_abutter_related_work()
        finally:
            self.related_work_geometry_cache.clear()
        QgsMessageLog.logMessage(f"Abutter related work took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)

        ws = self.ws
        alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
        startCell = 13
        for abutter in abutters:
            mbl = abutter['map_bk_lot']
            if not mbl or str(mbl).upper() == 'NULL':
                continue
            relAW = ', '.join(abutter_related_work.get(mbl, []))
            owner1 = self.safe(abutter['owner1'])
            formattedaddress = f"MAIL: {self.safe(abutter['formattedaddress'])}"
            locusaddress = self.safe(abutter['locusaddress'])
            alldeeds = self.safe(abutter['rawdeeds'])

            ws[f'A{startCell}'] = mbl
            ws[f'B{startCell}'] = f'OWNER: {owner1}'
            ws[f'B{startCell+1}'] = formattedaddress
            ws[f'A{startCell+1}'] = locusaddress
            ws[f'B{startCell+2}'] = relAW
            ws[f'A{startCell+3}'] = 'All Deeds:'
            ws[f'B{startCell+3}'] = alldeeds

            for cell, value in [(f'B{startCell}', owner1), (f'B{startCell+1}', formattedaddress), (f'B{startCell+2}', relAW), (f'B{startCell+3}', alldeeds)]:
                if len(str(value)) >= 115:
                    ws.row_dimensions[int(cell[1:])].height = 30
                    ws[cell].alignment = alignment
                    ws.merge_cells(start_row=int(cell[1:]), start_column=2, end_row=int(cell[1:]), end_column=8)
            startCell += 4

        ws.delete_rows(startCell, 200)
        for s in self.wb.sheetnames:
            if s != 'maptable':
                self.wb.remove(self.wb[s])

    def save(self):
        mtfile = os.path.join(self.jipath, f"{self.jobNo}_MapTable_{datetime.datetime.today().strftime('%Y.%m.%d')}.xlsx")
        QgsMessageLog.logMessage(f"Attempting to save Excel file to: {mtfile}", 'sGIS', level=Qgis.Info)
        QgsMessageLog.logMessage(f"Workbook sheets: {self.wb.sheetnames}", 'sGIS', level=Qgis.Info)
        try:
            self.wb.save(mtfile)
        except Exception as e:
            QgsMessageLog.logMessage(f"Failed to save Excel file: {e}", 'sGIS', level=Qgis.Critical)
            raise
        return mtfile

class ExcelPdfExporter:
    def __init__(self, iface, jipath, jobNo):
        self.iface = iface
        self.jipath = jipath
        self.jobNo = jobNo
        self.excel = None

    @staticmethod
    def log_timing(stage, start):
        QgsMessageLog.logMessage('{} took {:.2f} seconds'.format(stage, time.perf_counter() - start),
                                 'sGIS', level=Qgis.Info)

    @contextmanager
    def session(self):
        global _excel_session
        if _excel_session is None:
            _excel_session = _ExcelSession(self.iface)
        shared = _excel_session
        if shared.busy:
            raise RuntimeError('An Excel PDF export is already running. Wait for it to finish before starting another.')
        shared.busy = True
        shared.timer.stop()
        self.excel = shared.excel
        shared.excel = None
        succeeded = False
        try:
            if self.excel is not None:
                try:
                    self.excel.Workbooks.Count
                except com_error as error:
                    QgsMessageLog.logMessage('Cached Excel instance is unavailable; starting a new instance: {}'.format(error),
                                             'sGIS', level=Qgis.Warning)
                    self.excel = None
                else:
                    QgsMessageLog.logMessage('Reusing hidden Excel instance.', 'sGIS', level=Qgis.Info)
            yield
            succeeded = True
        finally:
            shared.excel = self.excel
            self.excel = None
            shared.busy = False
            if succeeded and shared.excel is not None:
                shared.timer.start()
            else:
                shared.close()

    def export_excel_to_pdf(self, excel_file, pdf_file, fit_to_one_page=False):
        if not os.path.isfile(excel_file):
            raise RuntimeError('Cannot export missing workbook: {}'.format(excel_file))
        workbook = None
        worksheet = None
        filename = os.path.basename(excel_file)
        try:
            if self.excel is None:
                start = time.perf_counter()
                self.excel = client.DispatchEx('Excel.Application')
                self.excel.Visible = False
                self.excel.Interactive = False
                self.excel.DisplayAlerts = False
                self.excel.ScreenUpdating = False
                self.excel.EnableEvents = False
                self.excel.AskToUpdateLinks = False
                self.excel.AutomationSecurity = 3
                self.log_timing('Excel startup and configuration', start)
            try:
                start = time.perf_counter()
                workbook = self.excel.Workbooks.Open(
                    os.path.abspath(excel_file), UpdateLinks=0, ReadOnly=True,
                    IgnoreReadOnlyRecommended=True, AddToMru=False, Notify=False)
                self.log_timing('{}: workbook open'.format(filename), start)
                worksheet = workbook.Worksheets(1)
                if fit_to_one_page:
                    set_output_stage('Contacts single-page print setup')
                    start = time.perf_counter()
                    worksheet.PageSetup.Zoom = False
                    worksheet.PageSetup.FitToPagesWide = 1
                    worksheet.PageSetup.FitToPagesTall = 1
                    self.log_timing('{}: single-page print setup'.format(filename), start)
                set_output_stage('{}: PDF rendering'.format(filename))
                start = time.perf_counter()
                worksheet.ExportAsFixedFormat(0, os.path.abspath(pdf_file), OpenAfterPublish=False)
                self.log_timing('{}: PDF rendering'.format(filename), start)
            finally:
                worksheet = None
                if workbook is not None:
                    start = time.perf_counter()
                    try:
                        workbook.Close(False)
                    finally:
                        workbook = None
                        self.log_timing('{}: workbook close'.format(filename), start)
        except com_error as error:
            raise RuntimeError('Cannot export {} to PDF using background Excel: {}'.format(filename, error)) from error

    def export_yellow_sheet(self):
        yfile = os.path.join(self.jipath, f"{self.jobNo}_YellowSheet_{datetime.datetime.today().strftime('%Y.%m.%d')}.xlsx")
        pfile = os.path.join(self.jipath, f"{self.jobNo}_YellowSheet_{datetime.datetime.today().strftime('%Y.%m.%d')}.pdf")
        if not os.path.exists(yfile):
            QgsMessageLog.logMessage('No YellowSheet - will generate...', 'sGIS', level=Qgis.Info)
            from .sgis_outputs import sgis_printYellowSheet
            yellowSheet_dialog = sgis_printYellowSheet(self.iface)
            start = time.perf_counter()
            yellowSheet_dialog.run()
            self.log_timing('YellowSheet workbook generation', start)

        self.export_excel_to_pdf(yfile, pfile)
        return yfile, pfile

    def export_map_table(self, mtfile):
        pfile2 = os.path.join(self.jipath, f"{self.jobNo}_MapTable_{datetime.datetime.today().strftime('%Y.%m.%d')}.pdf")
        self.export_excel_to_pdf(mtfile, pfile2)
        return pfile2

    def merge_pdfs(self, pdf_files, outfile):
        merger = PdfWriter()
        for filename in pdf_files:
            merger.append(filename)
        merger.write(outfile)
        merger.close()

class sgisPrintMapTableProcessor:
    def __init__(self, iface):
        self.iface = iface

    @output_progress('Generating MapTable')
    def process_job(self):
        feat = get_output_job(self.iface, self.process_job)
        if feat is None:
            return
        jobs_layer = self.iface.activeLayer()
        jobNo = feat["job_number"]
        jobYear = '20' + jobNo[:2]
        year = datetime.datetime.today().strftime('%Y')
        key = str(feat['map_bk_lot'])

        path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        if jobYear != year:
            year = jobYear

        jipath = os.path.join(path, "Job_Info")
        set_output_stage('MapTable template and job details')
        excel_builder = ExcelJobTableBuilder(feat, jobNo, jobYear, year, key, jipath)
        excel_builder.load_template('GIS_templates.xlsx')
        try:
            excel_builder.fill_job_info()
        except RuntimeError as error:
            excel_builder.wb.close()
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.iface.mainWindow(), 'MapTable', str(error))
            return
        import time
        set_output_stage('MapTable checking for missing abutters')
        start = time.time()
        abutters_dialog = sgis_abutters(self.iface)
        try:
            count = abutters_dialog.run(add_missing=True)
        except RuntimeError as error:
            excel_builder.wb.close()
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.iface.mainWindow(), 'MapTable', str(error))
            return
        QgsMessageLog.logMessage('Added {} missing abutter(s) in {:.2f} seconds; existing records retained.'.format(
            count, time.time() - start), 'sGIS', level=Qgis.Info)

        # Build Excel job table
        set_output_stage('MapTable job related-work search')
        excel_builder.fill_related_work(self.iface)
        set_output_stage('MapTable abutters and related-work search')
        excel_builder.fill_abutters(self.iface, jobNo)
        set_output_stage('Saving MapTable workbook')
        mtfile = excel_builder.save()
        QgsMessageLog.logMessage(f'Saving files: {mtfile}...', 'sGIS', level=Qgis.Info)

        # Export PDFs
        pdf_exporter = ExcelPdfExporter(self.iface, jipath, jobNo)
        start = time.time()
        try:
            set_output_stage('MapTable Excel startup and PDF rendering')
            with pdf_exporter.session():
                pfile2 = pdf_exporter.export_map_table(mtfile)
                QgsMessageLog.logMessage(f"Map table export took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
                start = time.time()
                set_output_stage('YellowSheet workbook and PDF rendering')
                yfile, pfile = pdf_exporter.export_yellow_sheet()
                QgsMessageLog.logMessage(f"Yellow sheet export took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'MapTable PDF Export', str(error))
            return
        outfile = os.path.join(jipath, f"{jobNo}_YellowSheet&MapTable_{datetime.datetime.today().strftime('%Y.%m.%d')}.pdf")
        set_output_stage('Merging YellowSheet and MapTable PDFs')
        start = time.time()
        pdf_exporter.merge_pdfs([pfile, pfile2], outfile)
        QgsMessageLog.logMessage(f"Merging PDFs took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
        QgsMessageLog.logMessage(f'Saving duplex and flushing temporary files: {outfile}...', 'sGIS', level=Qgis.Info)

        self.iface.setActiveLayer(jobs_layer)
        self.iface.messageBar().clearWidgets()

        # Cleanup
        set_output_stage('MapTable intermediate file cleanup')
        for f in [yfile, pfile, mtfile, pfile2]:
            try:
                os.remove(f)
            except Exception:
                pass

        resetLegend()

        # reSelect the original job feature
        selector = FeatureSelector(jobs_layer)
        selector.select_by_id(feat.id())

class sgis_printMapTable(object):
    def __init__(self, iface):
        self.iface = iface

    def run(self):
        processor = sgisPrintMapTableProcessor(self.iface)
        processor.process_job()
