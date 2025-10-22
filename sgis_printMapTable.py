from ast import Pass, Return
import os
import datetime
import time
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsExpression,  QgsFeatureRequest
)
from openpyxl import load_workbook
from openpyxl.styles import Alignment
from win32com import client
from pypdf import PdfWriter

from .sgis_abutters import sgis_abutters
from .sgis_config import jobsPath
from .sgis_utils import resetLegend, jobFolders
from .sgis_relatedwork import sgis_jobRelatedWorkFinder, sgis_abutterRelatedWorkFinder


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

    def safe(self, val, default=''):
        return default if str(val) == 'NULL' else val

    def load_template(self, template_file):
        fPath = os.path.join(os.path.dirname(os.path.realpath(__file__)), template_file)
        self.wb = load_workbook(fPath)
        self.ws = self.wb['maptable']

    def fill_job_info(self):
        ws = self.ws
        feat = self.feat
        jobNo = self.jobNo
        key = self.key

        ws['A1'] = self.safe(feat["folder_name"], 'N/A')
        ws['D2'] = self.safe(feat["town"], '').upper()
        ws['E2'] = self.safe(feat["county"], 'N/A')
        ws['F2'] = self.safe(feat["state"], '')
        ws['A3'] = f'Job#: {jobNo}'
        ws['B3'] = f'Rev#: {self.safe(feat["rev_no"], "")}'
        ws['C3'] = f'Type: {self.safe(feat["job_type"], "")}'
        ws['D3'] = f'Perimeter: {self.safe(feat["sPerimeter"], "")} L.Ft'
        ws['E3'] = f'Area: {self.safe(feat["area"], "")} Ac.'
        ws['F3'] = f'Centroid: {self.safe(feat["lat_lon"], "")}'
        ws['D4'] = self.safe(feat["zipcode"], '')
        ws['A6'] = key
        ws['B6'] = self.safe(feat["locus_addr"], '')
        ws['E6'] = self.safe(feat["folder_name"], '')

    def fill_related_work(self, iface):
        jobFinder = sgis_jobRelatedWorkFinder(iface)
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

    def abutters_exist_for_job(self, job_no):
        abutters_layer = QgsProject.instance().mapLayersByName('abutters')[0]
        expr = QgsExpression(f'"referrerj" = \'{job_no}\'')
        request = QgsFeatureRequest(expr)
        abutters = [f for f in abutters_layer.getFeatures(request)]
        return len(abutters) > 0
            
    def fill_abutters(self, iface, jobNo):
        layer3 = QgsProject.instance().mapLayersByName('abutters')[0]
        layer3.setSubsetString(f'"referrerj"=\'{jobNo}\'')
        abutters = list(layer3.getFeatures())
        
        # QgsMessageLog.logMessage(f"Abutters: " + str(abutters), 'sGIS', level=Qgis.Info)

        # Check if abutters already exist for this job
        if not self.abutters_exist_for_job(jobNo):
            QgsMessageLog.logMessage(f"No abutters found - will create.", 'sGIS', level=Qgis.Info)
            import time
            start = time.time()
            abutters_dialog = sgis_abutters(iface)
            abutters_dialog.run()
            QgsMessageLog.logMessage(f"SECONDARY Abutters creation took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
            layer3.reload()
            abutters = list(layer3.getFeatures())
            # QgsMessageLog.logMessage(f"Abutters: " + str(abutters), 'sGIS', level=Qgis.Info)
            
        if not abutters:
            QgsMessageLog.logMessage(f"Still no abutters found - will exit.", 'sGIS', level=Qgis.Warning)
            return
       
        finder = sgis_abutterRelatedWorkFinder(iface)
        import time
        start = time.time()
        abutter_related_work = finder.get_abutter_related_work()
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

    def export_excel_to_pdf(self, excel_file, pdf_file):
        excel = client.Dispatch("Excel.Application")
        excel.Interactive = False
        excel.Visible = True
        excel.DisplayAlerts = False
        sheets = excel.Workbooks.Open(excel_file)
        wks = sheets.Worksheets[0]
        wks.ExportAsFixedFormat(0, pdf_file)
        sheets.Close(False)
        sheets = None
        excel.Quit()
        excel = None

    def export_yellow_sheet(self):
        yfile = os.path.join(self.jipath, f"{self.jobNo}_YellowSheet_{datetime.datetime.today().strftime('%Y.%m.%d')}.xlsx")
        pfile = os.path.join(self.jipath, f"{self.jobNo}_YellowSheet_{datetime.datetime.today().strftime('%Y.%m.%d')}.pdf")
        if not os.path.exists(yfile):
            QgsMessageLog.logMessage('No YellowSheet - will generate...', 'sGIS', level=Qgis.Info)
            from .sgis_outputs import sgis_printYellowSheet
            yellowSheet_dialog = sgis_printYellowSheet(self.iface)
            yellowSheet_dialog.run()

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

    def process_job(self):
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        selected = jobs_layer.selectedFeatures()
        if not selected:
            QgsMessageLog.logMessage("No job feature selected.", 'sGIS', level=Qgis.Warning)
            return
        feat = selected[0]
        jobNo = feat["job_no"]
        jobYear = '20' + jobNo[:2]
        year = datetime.datetime.today().strftime('%Y')
        key = str(feat['map_bk_lot'])

        jobFolders(jobNo)
        if jobYear != year:
            year = jobYear

        path = os.path.join(jobsPath, year, jobNo)
        jipath = os.path.join(path, "Job_Info")
        os.makedirs(path, exist_ok=True)
        os.makedirs(jipath, exist_ok=True)
        import time
        start = time.time()
        abutters_dialog = sgis_abutters(self.iface)
        # THIS WILL CRASH IF ABUTTERS DON'T EXIST
        abutters_dialog.run()
        # TO FIX: CREATE ABUTTERS FIRST
        QgsMessageLog.logMessage(f"PRIMARY Abutters creation took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)

        # Build Excel job table
        excel_builder = ExcelJobTableBuilder(feat, jobNo, jobYear, year, key, jipath)
        excel_builder.load_template('GIS_templates.xlsx')
        excel_builder.fill_job_info()
        excel_builder.fill_related_work(self.iface)
        excel_builder.fill_abutters(self.iface, jobNo)
        mtfile = excel_builder.save()
        QgsMessageLog.logMessage(f'Saving files: {mtfile}...', 'sGIS', level=Qgis.Info)

        # Export PDFs
        pdf_exporter = ExcelPdfExporter(self.iface, jipath, jobNo)
        start = time.time()
        yfile, pfile = pdf_exporter.export_yellow_sheet()
        QgsMessageLog.logMessage(f"Yellow sheet export took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
        start = time.time()
        pfile2 = pdf_exporter.export_map_table(mtfile)
        QgsMessageLog.logMessage(f"Map table export took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
        outfile = os.path.join(jipath, f"{jobNo}_YellowSheet&MapTable_{datetime.datetime.today().strftime('%Y.%m.%d')}.pdf")
        start = time.time()
        pdf_exporter.merge_pdfs([pfile, pfile2], outfile)
        QgsMessageLog.logMessage(f"Merging PDFs took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
        QgsMessageLog.logMessage(f'Saving duplex and flushing temporary files: {outfile}...', 'sGIS', level=Qgis.Info)

        self.iface.setActiveLayer(jobs_layer)
        self.iface.messageBar().clearWidgets()

        # Cleanup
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