"""Canonical paths for package-owned resources."""

import os


PACKAGE_ROOT = os.path.dirname(os.path.abspath(__file__))
GUI_ROOT = os.path.join(PACKAGE_ROOT, "gui")
FORMS_ROOT = os.path.join(GUI_ROOT, "forms")
QML_ROOT = os.path.join(GUI_ROOT, "QML")
UI_ROOT = os.path.join(GUI_ROOT, "UI")
INITIALIZERS_ROOT = os.path.join(GUI_ROOT, "form_initializers")
ICONS_ROOT = os.path.join(GUI_ROOT, "icons")
RESOURCES_ROOT = os.path.join(PACKAGE_ROOT, "resources")
TEMPLATES_ROOT = os.path.join(RESOURCES_ROOT, "templates")
TOOLS360_ROOT = os.path.join(RESOURCES_ROOT, "360Tools")
GIS_TEMPLATES_PATH = os.path.join(RESOURCES_ROOT, "GIS_templates.xlsx")
