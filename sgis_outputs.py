# printMapTable has been moved to a separate module.

import os
import sys
import shutil
import datetime
from PyQt5.QtWidgets import QAction, QMessageBox, QDialog, QCheckBox
from PyQt5.QtGui import QIcon, QFont, QGuiApplication
from PyQt5.QtCore import Qt, QRectF, QVariant
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsPrintLayout, QgsUnitTypes, QgsLayoutSize,
    QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutItemScaleBar, QgsLayoutExporter,
    QgsExpression, QgsFeatureRequest, QgsVectorLayer, QgsField, QgsVectorFileWriter,
    QgsCoordinateTransform, QgsCoordinateReferenceSystem, QgsWkbTypes, QgsProcessingFeedback,
    QgsProcessingContext, QgsProcessingFeatureSourceDefinition, QgsGeometry, QgsSymbol
)
from qgis import processing
from win32com import client
from pypdf import PdfWriter

from .sgis_config import jobsPath, reportsPath, estimatesPath
from .sgis_utils import jobFolders, resetLegend
from .sgis_abutters import *
from .sgis_relatedwork import *
from .sgis_printMapTable import sgis_printMapTable

class sgis_printFolderLabel(object):
    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def __call__(self):
        self.action = QAction("PFL", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def initGui(self):

        icon = QIcon(os.path.dirname(__file__) + "/icons/sgis_voronoi.png")

        self.action = QAction(icon, "PFL", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.removeToolBarIcon(self.action)

    def run(self):
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        try:
            attribs = self.iface.activeLayer().selectedFeatures()[0]
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "No Selection",
                                 "Please ensure that you have a parcel selected\nand attempt to "
                                 "generate the output again.\n\n"
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        clientLast = attribs["folder_name"]
        clientFirst = attribs["folder_name"]
        clientName = attribs["client_name"]
        folderName = attribs["folder_name"]
        folderType = attribs["folder_type"]
        primaryContact = attribs["primary_contact"]
        jobNo = attribs["job_no"]
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        addr = attribs["locus_addr"]
        if str(addr) == 'NULL':
            addr = ''
        else:
            addr = addr

        town = attribs["town"]

        try:

            map_bk_lot = attribs["map_bk_lot"]
            mbl = map_bk_lot.split('-')
            mbLen = len(mbl)

            if mbLen == 1:
                map_bk_lot = map_bk_lot
            elif mbLen == 2:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
            elif mbLen == 3:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip('0')

        except Exception as e:
            map_bk_lot = 'N/A'

        jobType = attribs["job_type"]
        jobSubType = attribs['jobSubtype']
        
        if str(jobSubType) == 'NULL':
            jobSubType = ''
        else:
            jobSubType = ' | ' + jobSubType
        
        date_due = attribs["date_due"]

        jobFolders(jobNo)
 
        path = os.path.join(jobsPath, year, jobNo)  # need to programattically grab year
        jipath = os.path.join(path, "Job_Info")

        from openpyxl import load_workbook

        fPath = os.path.dirname(os.path.abspath(__file__)) + '\\GIS_templates.xlsx'
        wb = load_workbook(fPath)

        for s in range(len(wb.sheetnames)):
            if wb.sheetnames[s] == 'face':
                break
        wb.active = s

        sheets = wb.sheetnames

        for s in sheets:

            if s != 'face':
                sheet_name = wb[s]
                wb.remove(sheet_name)
        ws = wb.active

        try:
            ws['A1'] = folderName
            ws['A2'] = ''
            ws['B1'] = folderType
            if str(folderName) != str(clientName):
                ws['A2'] = clientName
                if str(clientName) != str(primaryContact):
                    ws['A2'] = 'c/o: ' + primaryContact
                    ws['A6'] = addr
                    ws['A7'] = town.upper()
                    ws['A10'] = map_bk_lot
                    ws['A12'] = jobType + jobSubType
                    ws['A15'] = jobNo
                    if str(date_due) == '1900-01-01':
                        ws['A20'] = ''
                    else:
                        ws['A20'] = date_due
                else:
                    ws['A3'] = ''
                    ws['A6'] = addr
                    ws['A7'] = town.upper()
                    ws['A10'] = map_bk_lot
                    ws['A12'] = jobType + jobSubType
                    ws['A15'] = jobNo
                    if str(date_due) == '1900-01-01':
                        ws['A20'] = ''
                    else:
                        ws['A20'] = date_due
                if str(clientName) != str(primaryContact):
                    ws['A3'] = 'c/o: ' + primaryContact
                else:
                    ws['A3'] = ''
            else:
                if str(clientName) != str(primaryContact):
                    ws['A2'] = 'c/o: ' + primaryContact
                    ws['A6'] = addr
                    ws['A7'] = town.upper()
                    ws['A10'] = map_bk_lot
                    ws['A12'] = jobType + jobSubType
                    ws['A15'] = jobNo
                    if str(date_due) == '1900-01-01':
                        ws['A20'] = ''
                    else:
                        ws['A20'] = date_due
                else:
                    ws['A3'] = ''
                    ws['A6'] = addr
                    ws['A7'] = town.upper()
                    ws['A10'] = map_bk_lot
                    ws['A12'] = jobType + jobSubType
                    ws['A15'] = jobNo
                    if str(date_due) in ('NULL', '1900-01-01'):
                        ws['A20'] = ''
                    else:
                        QgsMessageLog.logMessage('date_due: ' + str(date_due) + '...', 'sGIS', level=Qgis.Info)
                        ws['A20'] = date_due
                        
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Required input missing: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        facefile = str(jipath) + "\\" + jobNo + "_FolderFaceLabel_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        QgsMessageLog.logMessage('Saving file: ' + facefile + '...', 'sGIS', level=Qgis.Info)
        wb.save(facefile)
        resetLegend()


class sgis_printYellowSheet(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("PYS", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        try:
            attribs = self.iface.activeLayer().selectedFeatures()[0]
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "No Selection",
                                 "Please ensure that you have a parcel selected\nand attempt to "
                                 "generate the output again.\n\n"
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        date_requested = attribs["date_requested"]
        date_due = attribs["date_due"]
        jobNo = attribs["job_no"]
        revNo = attribs["rev_no"]
        folder_name = attribs["folder_name"]
        mail_addr = attribs["contact_addr"]
        locus_addr = attribs["locus_addr"]
        phone_mobile = attribs["phone_mobile"]
        phone_home = attribs["phone_home"]
        phone_work = attribs["phone_work"]
        extension = attribs["extension"]
        email_primary = attribs["email_primary"]
        email_secondary = attribs["email_secondary"]
        lowtide = attribs["lowtide"]
        zoning_district = attribs["zdistrict"]
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        if lowtide == 't':
            lowtide = 'YES'
        else:
            lowtide = ''

        lowtide_hrs = attribs["lowtide_hrs"]

        if lowtide == 'YES':
            pass
        else:
            lowtide_hrs = ''

        town = attribs["town"]
        try:
            map_bk_lot = attribs["map_bk_lot"]
            mbl = map_bk_lot.split('-')
            mbLen = len(mbl)

            if mbLen == 1:
                map_bk_lot = map_bk_lot
            elif mbLen == 2:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
            elif mbLen == 3:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip('0')

        except Exception as e:
            map_bk_lot = 'N/A'

        jobType = attribs["job_type"]
        jobSubType = attribs["jobSubtype"]

        if str(jobSubType) == 'NULL':
            jobSubType = ''
        else:
            jobSubType = jobSubType

        folderName = attribs["folder_name"]
        clientName = attribs["client_name"]
        folderType = attribs["folder_type"]
        clientRole = attribs["client_role"]
        primaryContact = attribs["primary_contact"]

        rate_rs = ''
        rate_cad = ''
        rate_fw = ''
        rate_misc = ''

        date_recorded = attribs["date_recorded"]
        recorded_by = attribs["recorded_by"]
        planbook_page = attribs["planbook_page"]

        job_desc = attribs["job_desc"]

        path = os.path.join(jobsPath, year, jobNo)
        jipath = os.path.join(path, "Job_Info")

        if not os.path.exists(path):
            os.makedirs(path)

        if not os.path.exists(jipath):
            os.makedirs(jipath)

        from openpyxl import load_workbook

        fPath = os.path.dirname(os.path.abspath(__file__)) + '\\GIS_templates.xlsx'
        wb = load_workbook(fPath)

        sheets = wb.sheetnames
        for s in sheets:

            if s != 'yellow':
                sheet_name = wb[s]
                wb.remove_sheet(sheet_name)

        for s in range(len(wb.sheetnames)):
            if wb.sheetnames[s] == 'yellow':
                break

        wb.active = s

        try:
            ws2 = wb.active
            ws2['B1'] = date_requested
            ws2['I1'] = jobNo
            ws2['I2'] = revNo

            if str(clientName) == str(folderName):
                pass
            else:
                from openpyxl.styles import PatternFill
            
            ws2['B4'] = folderName + ' (' + folderType + ')'
            ws2['B5'] = clientName
            ws2['B6'] = locus_addr
            ws2['F4'] = mail_addr
            ws2['B7'] = town
            ws2['B8'] = map_bk_lot
            ws2['F6'] = phone_mobile
            ws2['B9'] = clientRole
            ws2['B10'] = folderType
            ws2['C1'] = jobType
            ws2['C3'] = jobSubType
            ws2['B11'] = lowtide
            ws2['B12'] = lowtide_hrs
            ws2['C18'] = rate_rs
            ws2['C17'] = rate_cad
            ws2['C16'] = rate_fw
            ws2['C19'] = rate_misc

            if str(email_secondary) == 'NULL':
                ws2['F10'] = ''
            else:
                ws2['F10'] = email_secondary
            if str(email_primary) == 'NULL':
                ws2['F9'] = ''
            else:
                ws2['F9'] = email_primary
            if str(phone_work) == 'NULL':
                ws2['F7'] = ''
            else:
                ws2['F7'] = str(phone_work) + ' ' + str(extension)
            if str(phone_home) == 'NULL':
                ws2['F8'] = ''
            else:
                ws2['F8'] = phone_home
            if str(date_recorded) == '1900-01-01':
                ws2['B32'] = ''
            else:
                ws2['B32'] = date_recorded
            if str(recorded_by) == 'NULL':
                ws2['B33'] = ''
            else:
                ws2['B33'] = recorded_by
            if str(planbook_page) == 'NULL':
                ws2['B34'] = ''
            else:
                ws2['B34'] = planbook_page
            if str(zoning_district) == 'NULL':
                ws2['B36'] = ''
            else:
                ws2['B36'] = zoning_district

            if str(date_due) == '1900-01-01':
                ws2['B2'] = ''
            else:
                if str(date_due) == 'NULL':
                    ws2['B2'] = ''
                else:
                    ws2['B2'] = date_due

            if str(job_desc) == 'NULL':
                ws2['B40'] = ''
            else:
                ws2['A39'] = job_desc

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "REQUIRED FIELDS ARE EMPTY - check job and try again.\n\nDetails: " + str(
                                     exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        yellowfile = str(jipath) + "\\" + jobNo + "_YellowSheet_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        QgsMessageLog.logMessage('Saving file: ' + yellowfile + '...', 'sGIS', level=Qgis.Info)
        wb.save(yellowfile)
        resetLegend()

       
class sgis_printContacts(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("PC", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        self.identContacts()
        #resetLegend()

    def identContacts(self):


        aNo = 0

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        try:
            attribs = self.iface.activeLayer().selectedFeatures()[0]

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "No Selection",
                                 "Please ensure that you have a parcel selected\nand attempt to "
                                 "generate the output again.\n\n"
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        jobNo = attribs["job_no"]
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        jobID = attribs["sid"]

        path = os.path.join(jobsPath, year, jobNo)
        jipath = os.path.join(path, "Job_Info")
        QgsMessageLog.logMessage('Checking output folder: ' + path + '...', 'sGIS', level=Qgis.Info)
        if not os.path.exists(path):
            os.makedirs(path)
        QgsMessageLog.logMessage('Checking output folder: ' + jipath + '...', 'sGIS', level=Qgis.Info)
        if not os.path.exists(jipath):
            os.makedirs(jipath)

        from openpyxl import load_workbook

        fPath = os.path.dirname(os.path.abspath(__file__)) + '\\GIS_templates.xlsx'
        wb = load_workbook(fPath)

        # grab the correct worksheet
        for s in range(len(wb.sheetnames)):
            if wb.sheetnames[s] == 'contacts':
                break
        wb.active = s
        sheets = wb.sheetnames
        ws = wb.active

        for s in sheets:
            if s != 'contacts':
                sheet_name = wb.get_sheet_by_name(s)
                wb.remove_sheet(sheet_name)

        layer3 = QgsProject.instance().mapLayersByName('contacts')[0]
        exp = QgsExpression(u'"jobs_id" = \'%s\'' % (jobID))
        request = QgsFeatureRequest(exp)
        request.setSubsetOfAttributes(['jobs_id'], layer3.fields())
        request.setFlags(QgsFeatureRequest.NoGeometry)

        startCell = 3

        for f in layer3.getFeatures(request):

            try:
                aNo += 1
                ws['B2'] = str(jobNo) + ' Contacts:'               

                c1 = 'B' + str(startCell)
                c2 = 'B' + str(startCell + 2)
                c3 = 'C' + str(startCell + 3)
                c4 = 'C' + str(startCell + 4)
                c5 = 'C' + str(startCell + 2)
                c6 = 'E' + str(startCell + 3)
                c7 = 'E' + str(startCell + 4)
                c8 = 'G' + str(startCell + 3)
                c9 = 'G' + str(startCell + 4)
                c10 = 'I' + str(startCell + 3)

                ws[c1] = str(f["contact_type"])
                ws[c2] = str(f["contact_name"]) #A5
                ws[c3] = str(f["primary_contact"])
                ws[c4] = str(f["secondary_contact"])
                ws[c5] = str(f["contact_addr"])
                ws[c6] = str(f["phone_mobile"])
                ws[c7] = str(f["email_primary"])
                ws[c8] = str(f["phone_work"]) + ' ' + str(f["extension"])
                ws[c9] = str(f["email_secondary"])
                ws[c10] = str(f["phone_home"])

                startCell += 5

            except Exception as e:
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                         exc_tb.tb_lineno) + ' ' + str(e))
                return

        if aNo == 1:
            delRow = startCell
            ws.delete_rows(delRow, 100)
        else:
            delRow = startCell
            ws.delete_rows(delRow, 100)
        QgsMessageLog.logMessage(str(aNo) + ' contacts found.', 'sGIS', level=Qgis.Info)
        
        # Save the file
        cfile = str(jipath) + "\\" + jobNo + "_Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        pfile = str(jipath) + "\\" + jobNo + "_Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
        QgsMessageLog.logMessage('Saving file: ' + cfile + '...', 'sGIS', level=Qgis.Info)
        
                
        #save XLSX
        wb.save(cfile)


class sgis_printEstimates(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):
        self.action = QAction("P.EST", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font
        from openpyxl.styles.differential import DifferentialStyle
        from openpyxl.formatting.rule import Rule
    
        eTemplate = os.path.join(reportsPath + '\\GIS_Estimates_TEMPLATE.xlsx')
        efile = os.path.join(estimatesPath)
        
        # this is crashing
        # wb = openpyxl.Workbook()
        # ws = wb.active

        from openpyxl import load_workbook

        #this works but could be improved or combined with main template.  revisit.
        wb = load_workbook(eTemplate)
        ws = wb.active


        grey_fill = PatternFill(bgColor="DDDDDD")
        dxf = DifferentialStyle(fill=grey_fill)
        r = Rule(type="expression", dxf=dxf, stopIfTrue=True)
        r.formula = ['$I1="A"']
        ws.conditional_formatting.add("A1:I9999", r)

        ws['A1'] = 'job_no'
        ws['B1'] = 'rev_no'
        ws['C1'] = 'job_type'
        ws['D1'] = 'client_name'
        ws['E1'] = 'town'
        ws['F1'] = 'locus_addr'
        ws['G1'] = 'folder_name'
        ws['H1'] = 'date_requested'
        ws['I1'] = 'active'

        hdrfont = Font(size=12, bold=True)
        for cell in ws["1:1"]:
            cell.font = hdrfont

        def get_jobNo(j):
            return j['job_no']

        def makeRow(active, j, ws):
            job_no = str(j["job_no"])
            rev_no = str(j["rev_no"])
            job_type = str(j["job_type"])
            client_name = str(j["client_name"])
            town = str(j["town"])
            locus_addr = str(j["locus_addr"])
            folder_name = str(j["folder_name"])
            date_requested = str(j["date_requested"])
            row = job_no + "|" + rev_no + "|" + job_type + "|" + client_name \
                  + "|" + town + "|" + locus_addr + "|" + folder_name + "|" + date_requested + "|" + active
            return row

        def writeActives(active, j, ws):
            if active == 'A':
                row = makeRow(active, j, ws)
                # QgsMessageLog.logMessage('row: ' + row + '...', 'sGIS', level=Qgis.Info)
                row = list(row.split("|"))
                ws.append(row)
            else:
                pass

        def writeInactives(active, j, ws):
            if active == 'A':
                pass
            else:
                row = makeRow(active, j, ws)
                # QgsMessageLog.logMessage('row: ' + row + '...', 'sGIS', level=Qgis.Info)
                row = list(row.split("|"))
                ws.append(row)

        exT = QgsExpression(u'"active" = \'%s\'' % ('True'))
        exF = QgsExpression(u'"active" = \'%s\'' % ('False'))
        requestT = QgsFeatureRequest(exT)
        requestT.setFlags(QgsFeatureRequest.NoGeometry)
        requestF = QgsFeatureRequest(exF)
        requestF.setFlags(QgsFeatureRequest.NoGeometry)

        activeJobs = sorted(self.vl.getFeatures(requestT), key=get_jobNo)
        inactiveJobs = sorted(self.vl.getFeatures(requestF), key=get_jobNo)

        for j in activeJobs:
            estimate = str(j["estimate"])
            if estimate == 'False':
                pass
            else:
                active = str(j["active"])
                if active == 'True':
                    active = 'A'
                    writeActives(active, j, ws)
                else:
                    active = ''
                    pass

        for j in inactiveJobs:
            estimate = str(j["estimate"])
            if estimate == 'False':
                pass
            else:
                active = str(j["active"])
                if active == 'True':
                    active = 'A'
                    pass
                else:
                    active = ''
                    writeInactives(active, j, ws)

        for column_cells in ws.columns:
            try:
                length = max(len(cell.value) + 5 for cell in column_cells)
                ws.column_dimensions[column_cells[0].column_letter].width = length
            except Exception as e:
                pass

        QgsMessageLog.logMessage('Saving file: ' + efile + '...', 'sGIS', level=Qgis.Info)
        wb.save(efile)


class sgis_printMapView(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):
        self.action = QAction("PMV", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        import datetime

        jstd = os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_std.qml'
        jprn =  os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_print.qml'
        astd =  os.path.dirname(os.path.realpath(__file__)) + '/qml/abutters_std.qml'
        aprn =  os.path.dirname(os.path.realpath(__file__)) + '/qml/abutters_print.qml'

        year = datetime.datetime.today().strftime('%Y')
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        try:
            attribs = self.iface.activeLayer().selectedFeatures()[0]
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "No Selection",
                                 "Please ensure that you have a parcel selected\nand attempt to "
                                 "generate the output again.\n\n"
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        jobNo = attribs["job_no"]
        jobType = attribs["job_type"]
        jobSubType = attribs["jobSubtype"]
        county = attribs["county"]
        jobYear = '20' + jobNo[:2]

        ids = [attribs.id()]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        folder_name = attribs["folder_name"]

        path = os.path.join(jobsPath, year, jobNo)
        jipath = os.path.join(path, "Job_Info")

        QgsMessageLog.logMessage('Checking output folder: ' + path + '...', 'sGIS', level=Qgis.Info)
        if not os.path.exists(path):
            os.makedirs(path)
        QgsMessageLog.logMessage('Checking output folder: ' + jipath + '...', 'sGIS', level=Qgis.Info)
        if not os.path.exists(jipath):
            os.makedirs(jipath)

        cfile = str(jipath) + "\\" + jobNo + "_MapView_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
     
        # enable abutters print style | filter: reffererj = job_no
        self.vl = QgsProject.instance().mapLayersByName('abutters')[0]
        self.vl.loadNamedStyle(aprn)
        self.vl.setSubsetString('"referrerj"=\'%s\'' % jobNo)

        # enable jobs print style | filter: job_no = job_no

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.vl.selectAll()
        self.clone_layer = processing.run("native:saveselectedfeatures", {'INPUT': self.vl, 'OUTPUT': 'memory:'})['OUTPUT']
        self.vl.removeSelection()
        QgsProject.instance().addMapLayer(self.clone_layer)

        self.ol = QgsProject.instance().mapLayersByName('output')[0]

        self.vl.loadNamedStyle(jprn)
        self.vl.setSubsetString('"job_no"=\'%s\'' % jobNo)
        currentScale = self.iface.mapCanvas().scale()

        # generate output
        self.make_pdf(cfile, jobNo, folder_name, jobType, county, cfile)

        # enable abutters standard style | filter: n/a
        self.vl = QgsProject.instance().mapLayersByName('abutters')[0]
        self.vl.loadNamedStyle(astd)
        self.vl.setSubsetString('')

        # enable jobs standard style | filter: n/a
        # QgsMessageLog.logMessage('qmlPath: ' + str(qmlPath) + '...', 'sGIS', level=Qgis.Info)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.vl.loadNamedStyle(jstd)
        self.vl.setSubsetString('"supp_type"=\'%s\'' % 'X')

        # disable all type-specific layers:
        self.toggleLayer('HAT_2015', 0)
        self.toggleLayer('75ft_SB_HAT_2015', 0)
        # self.toggleLayer('S_Fld_Haz_Ar', 0)
        # self.toggleLayer('S_Fld_Haz_Ar VE', 0)

        layer = QgsProject.instance().mapLayersByName('output')[0]
        QgsProject.instance().removeMapLayer(layer.id())
        self.iface.messageBar().clearWidgets()
        resetLegend()
        
        self.iface.setActiveLayer(self.vl)
        self.vl.selectByIds(ids)
        self.iface.mapCanvas().zoomScale(currentScale)
        self.vl.triggerRepaint()
        self.reset()
        resetLegend()

    def spin(self, seconds):
        import time
        """Pause for set amount of seconds, replaces time.sleep so program doesn't stall"""
        time_end = time.time() + seconds
        while time.time() < time_end:
            QGuiApplication.processEvents()

    def toggleLayer(self, layer, status):
        # QgsMessageLog.logMessage('TOGGLE: ' + layer + '...', 'sGIS', level=Qgis.Info)
        try:
            lyr = QgsProject.instance().mapLayersByName(layer)[0]
            if status == 0:
                QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(False)
            else:
                QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(True)
        except Exception as e:
            pass

    def make_pdf(self, cf, jn, fn, jt, county, cfile):

        # QGuiApplication.setOverrideCursor(Qt.WaitCursor)
        if str(fn) == 'NULL':
            fn = 'Folder Name'
        else:
            fn = fn

        jobType = jt

        # enable layers based on job_type
        if jt == 'BRSDP':
            jt = 'SDP'
        else:
            jt = jt

        if jt == 'SDP':
            self.toggleLayer('HAT_2015', 1)
            self.toggleLayer('75ft_SB_HAT_2015', 1)
            self.toggleLayer('S_FIRM_PAN', 1)

        elif jt == 'MIS':
            self.toggleLayer('S_Fld_Haz_Ar', 1)
            self.toggleLayer('S_Fld_Haz_Ar VE', 1)
            self.toggleLayer('S_FIRM_PAN', 1)

        else:
            pass

        title = str(jn) + ' (' + str(jobType) + ')' + ' | ' + str(fn)

        project = QgsProject.instance()
        l = QgsPrintLayout(project)
        l.initializeDefaults()
        l.setUnits(QgsUnitTypes.LayoutMillimeters)
        page = l.pageCollection().pages()[0]

        msg = QMessageBox()
        msg.setWindowTitle('Select Orientation')
        msg.setText('Select the desired orientation for the mapView:')
        portrait = msg.addButton('Portrait', QMessageBox.AcceptRole)
        landscape = msg.addButton('Landscape', QMessageBox.AcceptRole)
        cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
        msg.setDefaultButton(portrait)
        QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
        msg.exec_()
        msg.deleteLater()
        QGuiApplication.restoreOverrideCursor()

        if msg.clickedButton() is portrait:
            paperSize = self.setPaperSizePortrait()
            QgsMessageLog.logMessage('Saving file: ' + cfile + '...', 'sGIS', level=Qgis.Info)
        elif msg.clickedButton() is landscape:
            paperSize = self.setPaperSizeLandscape()
            QgsMessageLog.logMessage('Saving file: ' + cfile + '...', 'sGIS', level=Qgis.Info)
        else:
            QgsMessageLog.logMessage('DEBUG: MapView Export CANCELLED.', 'sGIS', level=Qgis.Info)
            return

        page.setPageSize(QgsLayoutSize(paperSize[0], paperSize[1]))

        lm = 10  # left margin
        tm = 30  # upper margin
        bm = 65  # lower margin

        refSize = paperSize[0]
        if paperSize[1] < refSize:
            refSize = paperSize[1]

        # add map
        x, y = lm, tm
        w, h = paperSize[0] - 2 * lm, paperSize[1] - bm

        theMap = QgsLayoutItemMap(l)
        theMap.updateBoundingRect()
        theMap.setRect(QRectF(x, y, w, h))
        theMap.setPos(x, y)
        theMap.setFrameEnabled(True)
        # theMap.setScale(4000)
        
        theMap.setLayers(project.mapThemeCollection().masterVisibleLayers())  # remember ANNOTATION!
        theMap.setExtent(self.iface.mapCanvas().extent())
        theMap.attemptSetSceneRect(QRectF(x, y, w, h))
        l.addItem(theMap)

        titleFont = QFont("Arial", 20)
        titleFont.setBold(True)

        titleLabel = QgsLayoutItemLabel(l)
        titleLabel.setText(title)
        titleLabel.setPos(lm, 10)
        titleLabel.setFont(titleFont)
        titleLabel.adjustSizeToText()
        l.addItem(titleLabel)

        scaleBar = QgsLayoutItemScaleBar(l)
        scaleBar.setLinkedMap(theMap)
        scaleBar.applyDefaultSettings()
        scaleBar.applyDefaultSize(QgsUnitTypes.DistanceFeet)

        scaleBar.setNumberOfSegmentsLeft(0)
        scaleBar.setNumberOfSegments(5)
        scaleBar.update()
        scaleBar.setPos(lm, tm + (paperSize[1] - bm) + 10)

        l.addItem(scaleBar)

        exporter = QgsLayoutExporter(l)
        pdf_settings = exporter.PdfExportSettings()  # dpi?
        exporter.exportToPdf(cf, pdf_settings)
        
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        jobYear = '20' + jn[:2]
        if jobYear == year:
            year = year
        else:
            year = jobYear
            
        path = os.path.join(jobsPath, year, jn)  # need to programattically grab year
        jipath = os.path.join(path, "Job_Info")
        
        cfile = str(jipath) + "\\" + jn + "_Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        pfile = str(jipath) + "\\" + jn + "_Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
        mvfile = str(jipath) + "\\" + jn + "_MapView_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
        outfile = str(jipath) + "\\" + jn+ "_MapView&Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"

        #convert to PDF
        excel = client.Dispatch("Excel.Application")
        excel.Interactive = False
        excel.Visible = False
        excel.DisplayAlerts = False
        
        sheets = excel.Workbooks.Open(cfile)
        wks = sheets.Worksheets[0]
        wks.ExportAsFixedFormat(0,pfile)
        sheets.Close(False)
        sheets = None
        excel.Quit()
        excel = None
        
        filenames = [mvfile, pfile]
        merger = PdfWriter()
        for filename in filenames:
            merger.append(filename)
        merger.write(outfile)
        merger.close()
        merger = None
        
        try:
            os.remove(cfile)
            os.remove(pfile)
            os.remove(mvfile)
        
        except Exception as e:
            pass

    def setPaperSizePortrait(self):

        longSide = 279
        shortSide = 216
        width = shortSide
        height = longSide

        return width, height

    def setPaperSizeLandscape(self):

        longSide = 216
        shortSide = 279
        width = shortSide
        height = longSide

        return width, height

    def reset(self):

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs_init.py'
        form_config = self.iface.activeLayer().editFormConfig()
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/supplementals.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/supplementals_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)


class sgis_printSiteMap(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):
        self.action = QAction("PMV", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        try:
            attribs = self.iface.activeLayer().selectedFeatures()[0]
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "No Selection",
                                 "Please ensure that you have a parcel selected\nand attempt to "
                                 "generate the output again.\n\n"
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        ids = [attribs.id()]

        jobNo = attribs["job_no"]
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        self.vl.setSubsetString('"job_no"=\'%s\'' % jobNo)

        path = os.path.join(jobsPath, year, jobNo)
        dwgpath = os.path.join(path, "dwg")

        QgsMessageLog.logMessage('Checking output folder: ' + path + '...', 'sGIS', level=Qgis.Info)

        if not os.path.exists(path):
            os.makedirs(path)

        if not os.path.exists(dwgpath):
            os.makedirs(dwgpath)

        ifile = str(dwgpath) + "\\site.jpg"

        QgsMessageLog.logMessage('Saving file: ' + ifile + '...', 'sGIS', level=Qgis.Info)

        std =  os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_std.qml'
        prn =  os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_print.qml'
        sMap =  os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_siteMap.qml'

        currentScale = self.iface.mapCanvas().scale()

        layersNames = []
        for i in self.iface.mapCanvas().layers():
            layersNames.append(str(i.name()))

        for l in layersNames:
            self.toggleLayer(l, 0)

        self.toggleLayer('USA_Topo_Maps', 1)
        # QgsMessageLog.logMessage('USA_Topo_Maps...', 'sGIS', level=Qgis.Info)
        self.toggleLayer('jobs', 1)
        self.toggleLayer('ng911rdss', 1)

        QgsProject.instance().layerTreeRoot().findGroup('IMAGERY').setItemVisibilityChecked(1)
        QgsProject.instance().layerTreeRoot().findGroup('State Orthos').setItemVisibilityChecked(1)

        self.iface.mapCanvas().zoomScale(8000)

        self.vl.loadNamedStyle(prn)
        self.vl.triggerRepaint()
        self.make_jpg(dwgpath, jobNo)

        self.vl.loadNamedStyle(std)

        for l in layersNames:
            self.toggleLayer(l, 1)

        self.toggleLayer('USA_Topo_Maps', 0)
        self.vl.triggerRepaint()
        self.iface.mapCanvas().zoomScale(currentScale)
        self.vl.setSubsetString('"supp_type"=\'%s\'' % 'X')
        self.vl.selectByIds(ids)
        self.reset()
        resetLegend()
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

    def make_jpg(self, cf, jn):

        project = QgsProject.instance()
        l = QgsPrintLayout(project)
        l.initializeDefaults()
        l.setUnits(QgsUnitTypes.LayoutMillimeters)
        page = l.pageCollection().pages()[0]

        paperSize = self.setPaperSizeLandscape()
        page.setPageSize(QgsLayoutSize(paperSize[0], paperSize[1]))

        lm = 10  # left margin
        tm = 10  # upper margin
        bm = 20  # lower margin

        refSize = paperSize[0]
        if paperSize[1] < refSize:
            refSize = paperSize[1]

        # add map
        x, y = lm, tm
        w, h = paperSize[0] - 2 * lm, paperSize[1] - bm

        theMap = QgsLayoutItemMap(l)
        theMap.updateBoundingRect()
        theMap.setRect(QRectF(x, y, w, h))
        theMap.setPos(x, y)
        theMap.setFrameEnabled(True)

        theMap.setLayers(project.mapThemeCollection().masterVisibleLayers())  # remember ANNOTATION!
        theMap.setExtent(self.iface.mapCanvas().extent())
        theMap.attemptSetSceneRect(QRectF(x, y, w, h))
        l.addItem(theMap)

        exporter = QgsLayoutExporter(l)
        jpg_settings = exporter.ImageExportSettings()  # dpi?

        res = exporter.exportToImage(cf + '\\site.jpg', jpg_settings)
        if res != QgsLayoutExporter.Success:
            res = exporter.exportToImage(cf + '\\site-1.jpg', jpg_settings)

    def toggleLayer(self, layer, status):
        # QgsMessageLog.logMessage('TOGGLE: ' + layer + '...', 'sGIS', level=Qgis.Info)
        lyr = QgsProject.instance().mapLayersByName(layer)[0]
        if status == 0:
            QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(False)
        else:
            QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(True)

    def setPaperSizePortrait(self):

        longSide = 297
        shortSide = 210
        width = shortSide
        height = longSide

        return width, height

    def setPaperSizeLandscape(self):

        longSide = 210
        shortSide = 297
        width = shortSide
        height = longSide

        return width, height

    def reset(self):

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs_init.py'
        form_config = self.iface.activeLayer().editFormConfig()
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/supplementals.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/supplementals_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)


class sgis_exportPotreeOLD(object):

    def __init__(self, iface, ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC):

        self.iface = iface
        self.useJobNo = ujnV
        self.pageName = pnV
        self.fileLAS = fLV
        self.filePLY = fPV
        self.fileOBJ = fOV
        self.objX = oX
        self.objY = oY
        self.objZ = oZ
        self.objScale = oS
        self.objRotation = oR
        self.objParams = []
        self.includeContours = iC
        self.filePanos = 'YES'


    def initGui(self, ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC):

        self.run(ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC)

    def run(self, ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC):

        self.useJobNo = ujnV
        self.pageName = pnV
        self.fileLAS = fLV
        self.filePLY = fPV
        self.fileOBJ = fOV
        self.objX = oX
        self.objY = oY
        self.objZ = oZ
        self.objScale = oS
        self.objRotation = oR
        self.objParams = []
        self.includeContours = iC
        self.filePanos = 'YES'

        import math
        try:
            self.objRotation = float(self.objRotation)
            self.objRotation = self.objRotation *(math.pi/180)
        except Exception as e:
            self.objRotation = self.objRotation

        QgsMessageLog.logMessage('Starting PotreeConverter.EXE...', 'sGIS', level=Qgis.Info)
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        aLayer = self.iface.activeLayer()
        feats_count = aLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText('Choose the correct job feature and click OK to proceed.')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
            else:
                QgsMessageLog.logMessage('DEBUG: exportPotree cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return
        else:
            job = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = job["job_no"]
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Job')
            msg.setText(str(jobNo) + ' is selected. Do you want to export that selection or choose a new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()

            if msg.clickedButton() is cont:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                self.select_changed()
            elif msg.clickedButton() is new:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the correct job feature and click OK to proceed.')
                cont = msg.addButton('Continue', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(cont)
                msg.exec_()
                msg.deleteLater()
                if msg.clickedButton() is cont:
                    for a in self.iface.mainWindow().children():

                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('FIRST RUN: Previous selection has been cleared.',
                                                     'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()

                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: exportPotree cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

        QgsMessageLog.logMessage('Potree Generation Complete.', 'sGIS', level=Qgis.Info)
        resetLegend()
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

    def select_changed(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            feat = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = str(feat["job_no"])
            import datetime
            import subprocess
            year = datetime.datetime.today().strftime('%Y')
            jobYear = '20' + jobNo[:2]

            if jobYear == year:
                year = year
            else:
                year = jobYear

            if str(self.useJobNo) == 'True':
                self.pageName = jobNo
            else:
                self.pageName = self.pageName

            self.objParams.append(self.pageName)
            self.objParams.append(self.objX)
            self.objParams.append(self.objY)
            self.objParams.append(self.objZ)
            self.objParams.append(self.objScale)
            self.objParams.append(self.objRotation)
            QgsMessageLog.logMessage('.OBJ Params: ' + str(self.objParams), 'sGIS', level=Qgis.Info)

            path = os.path.join(jobsPath, year, jobNo)  # need to programattically grab year
            jipath = os.path.join(path, "Job_Info")
            supath = os.path.join(path, "survey")
            panopath = supath + "\\360Pano\\"
            jobFolders(jobNo)
            town = str(feat["town"])

            self.strObjParams = str(self.objParams)
            self.strObjParams = self.strObjParams.replace('\'', '')
            self.strObjParams = self.strObjParams.replace(' ', '')
            self.strObjParams = self.strObjParams.replace('[', '')
            self.strObjParams = self.strObjParams.replace(']', '')

            QgsMessageLog.logMessage('fileLAS: ' + str(self.fileLAS), 'sGIS', level=Qgis.Info)
            command = ["c:\\program files\\qgis 3.40.1\\bin\\converter\\PotreeConverter.exe", self.fileLAS, "-o", supath, "-p",
                       self.strObjParams,
                       "--overwrite"]
            subprocess.check_call(command, stderr=subprocess.STDOUT, shell=False)

            if str(self.filePanos) == '':
                QgsMessageLog.logMessage('EXCLUDE PANOS', 'sGIS', level=Qgis.Info)
            else:
                if os.path.exists(supath + "\\pointclouds\\" + self.pageName + "\\360Pano"):
                    shutil.rmtree(supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
                    shutil.copytree(panopath, supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
                else:
                    if not os.path.exists(panopath):
                        os.makedirs(panopath)
                        shutil.copytree(panopath, supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
                    else:
                        shutil.copytree(panopath, supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
    
            if str(self.filePLY) == '':
                QgsMessageLog.logMessage('EXCLUDE .PLY', 'sGIS', level=Qgis.Info)
            else:
                QgsMessageLog.logMessage('filePLY: ' + str(self.filePLY), 'sGIS', level=Qgis.Info)
                shutil.copyfile(self.filePLY, supath + "\\pointclouds\\" + self.pageName + "\\" + self.pageName + ".ply")

            if str(self.fileOBJ) == '':
                QgsMessageLog.logMessage('EXCLUDE .OBJ', 'sGIS', level=Qgis.Info)
            else:
                QgsMessageLog.logMessage('fileOBJ: ' + str(self.fileOBJ), 'sGIS', level=Qgis.Info)
                shutil.copyfile(self.fileOBJ, supath + "\\pointclouds\\" + self.pageName + "\\" + self.pageName + ".obj")

            if str(self.includeContours) == 'NO':
                QgsMessageLog.logMessage('EXCLUDE CONTOURS', 'sGIS', level=Qgis.Info)
            else:
                self.fileGeoJSON = gispath + "\\contours.geojson"
                QgsMessageLog.logMessage('fileGeoJSON: ' + str(self.fileGeoJSON), 'sGIS', level=Qgis.Info)
                shutil.copyfile(self.fileGeoJSON, supath + "\\pointclouds\\" + self.pageName + "\\" + self.pageName + ".geojson")

            self.pcFolder = supath + "\\pointclouds\\" + self.pageName
            self.htmlFile = supath + "\\" + self.pageName + ".html"
            self.wwwRootFolder = wwwRootFolder
            self.wwwPCFolder = self.wwwRootFolder + '\\pointclouds\\' + self.pageName
            self.wwwURL = wwwURL + self.pageName + '.html'
            QgsMessageLog.logMessage('wwwRootFolder: ' + str(self.wwwRootFolder), 'sGIS', level=Qgis.Info)
            QgsMessageLog.logMessage('url: ' + str(self.wwwURL), 'sGIS', level=Qgis.Info)

            from distutils import file_util, dir_util

            distutils.file_util.copy_file(self.htmlFile, self.wwwRootFolder)
            # distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)
            
            if not os.path.exists(self.wwwPCFolder):
                os.makedirs(self.wwwPCFolder)
                os.makedirs(self.wwwPCFolder + "\\360Pano")
                distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)

            else:
              if not os.path.exists(self.wwwPCFolder + "\\360Pano"):
                    os.makedirs(self.wwwPCFolder + "\\360Pano")
                    distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)
              else:
                  distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)            

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))


class sgis_allOutputs(object):

    def __init__(self, iface):
        self.iface = iface

    def run(self):
        QgsMessageLog.logMessage('Generating Folder Face Label...', 'sGIS', level=Qgis.Info)
        self.folderFace_dialog = sgis_printFolderLabel(self.iface)
        self.folderFace_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        
        QgsMessageLog.logMessage('Generating Yellow Sheet...', 'sGIS', level=Qgis.Info)
        self.yellowSheet_dialog = sgis_printYellowSheet(self.iface)
        self.yellowSheet_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        
        QgsMessageLog.logMessage('Generating MapTable...', 'sGIS', level=Qgis.Info)
        self.mapTable_dialog = sgis_printMapTable(self.iface)
        self.mapTable_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)

        QgsMessageLog.logMessage('Generating Contacts...', 'sGIS', level=Qgis.Info)
        self.contacts_dialog = sgis_printContacts(self.iface)
        self.contacts_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)

        QgsMessageLog.logMessage('Generating MapView...', 'sGIS', level=Qgis.Info)
        self.mapView_dialog = sgis_printMapView(self.iface)
        self.mapView_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
                
        QgsMessageLog.logMessage('Generating SiteMap...', 'sGIS', level=Qgis.Info)
        self.siteMap_dialog = sgis_printSiteMap(self.iface)
        self.siteMap_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        
