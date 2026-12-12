from qgis.PyQt.QtWidgets import QLineEdit, QCheckBox, QComboBox

# nameField = None

myDialog = None
stackedWidget = None

def formOpen(dialog, layerid, featureid):

    global myDialog
    myDialog = dialog
    main(dialog)

def main(dialog):

        isClient = dialog.findChild(QCheckBox, "isClient")
        isFolder = dialog.findChild(QCheckBox, "isFolder")
        contactType = dialog.findChild(QComboBox, "contactType")
        entity = dialog.findChild(QLineEdit, "entity")
        entity_address = dialog.findChild(QLineEdit, "entity_address")
        
        primaryContact = dialog.findChild(QLineEdit, "primaryContact")
        primaryPhone = dialog.findChild(QLineEdit, "primaryPhone")
        primaryEmail = dialog.findChild(QLineEdit, "primaryEmail")
        secondaryContact = dialog.findChild(QLineEdit, "secondaryContact")
        secondaryPhone = dialog.findChild(QLineEdit, "secondaryPhone")
        secondaryEmail = dialog.findChild(QLineEdit, "secondaryEmail")
        
        relatedWork = dialog.findChild(QLineEdit, "relatedWork")
        notes = dialog.findChild(QLineEdit, "notes")
        
        if primaryContact.text() == 'NULL':
            primaryContact.setText(entity.text())
        else:
            pass
        
        if primaryEmail.text() == 'NULL':
            primaryEmail.setText('')
        else:
            pass
            
        if secondaryContact.text() == 'NULL':
            secondaryContact.setText('')
        else:
            pass
            
        if secondaryEmail.text() == 'NULL':
            secondaryEmail.setText('')
        else:
            pass
            
        if relatedWork.text() == 'NULL':
            relatedWork.setText('')
        else:
            pass
            
        if notes.text() == 'NULL':
            notes.setText('')
        else:
            pass      
