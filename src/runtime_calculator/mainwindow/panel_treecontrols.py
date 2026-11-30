from ..gui.abstract_widget import TRTAbstractWidget

ID_BTN_ADD_LATEST   = "btn_add_latest"
ID_BTN_ADD_SELECTED = "btn_add_selected"
ID_BTN_CLEAR        = "btn_clear_list"

class TRTTreeControlsWidget(TRTAbstractWidget):
	"""Add/Clear Trim Items"""

	def __init__(self, ui_manager:object):

		super().__init__(ui_manager)

		self._btn_add_latest = self._ui.Button({
			"Weight": 0,
			"Text": "Add Latest",
			"ToolTip": "Add the \"latest\" items by filter to the existing list<hr/>Option + Click: Clear and add latest",
			"ID": ID_BTN_ADD_LATEST,
		})
		self._btn_add_selected = self._ui.Button({
			"Weight": 0,
			"Text": "Add Selected",
			"ToolTip": "Add the selected media pool items to the list<hr/>Option + Click: Clear and add selected",
			"ID": ID_BTN_ADD_SELECTED,
		})
		self._btn_clear = self._ui.Button({
			"Weight": 0,
			"Text": "Clear",
			"ToolTip": "Clear the current list<hr/>Option + Click: Remove selected list items",
			"ID": ID_BTN_CLEAR,
			"Enabled": False,
		})

	def set_enabled(self, is_enabled:bool, tree_is_populated:bool=True):

		self._btn_add_latest.Enabled   = is_enabled
		self._btn_add_selected.Enabled = is_enabled
		self._btn_clear.Enabled        = is_enabled and tree_is_populated

	def layout(self) -> object:

		return self._ui.HGroup([
			self._btn_add_latest,
			self._btn_add_selected,
			self._ui.HGap(),
			self._btn_clear
		])

	def button_add_latest(self) -> object:
		"""Add Latest button widget"""

		return self._btn_add_latest

	def button_add_selected(self) -> object:
		"""Add Selected button widget"""

		return self._btn_add_selected

	def button_clear(self) -> object:
		"""Clear button widget"""

		return self._btn_clear