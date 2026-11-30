"""
Main app controller for the main window widget
"""

from __future__ import annotations

import logging, typing

from . import eventdispatcher, mainwidget
from .. import keychanger
from ..utils import trim_info, match_info, marker_info, select_reels

from resolvecommon import formatting

if typing.TYPE_CHECKING:
	import DaVinciResolveScript as dvrtypes

class TRTMainWindowController:
	"""Main application window controller"""

	def __init__(self,
	    project_manager :dvrtypes.Resolve,
	    fusion          :dvrtypes.Fusion,
		main_widget     :mainwidget.TRTMainWidget,
		/,
		match_options   :match_info.TRTLatestMatchOptions,
		trim_options    :trim_info.TRTTrimOptions,
		marker_options  :marker_info.TRTMarkerOptions
	):

		self._project_manager = project_manager
		self._fusion          = fusion  # For the Save File dialog... hmmmm...

		self._main_widget = main_widget
		"""Main window widget"""

		self._key_changer = keychanger.TRTKeyChanger()
		self._key_changer.register_button(self._main_widget.tree_list_controls().button_add_latest(),   keychanger.TRTKeyChangerStates.ALT, "Get Latest")
		self._key_changer.register_button(self._main_widget.tree_list_controls().button_add_selected(), keychanger.TRTKeyChangerStates.ALT, "Get Selected")
		self._key_changer.register_button(self._main_widget.tree_list_controls().button_clear(),        keychanger.TRTKeyChangerStates.ALT, "Remove")
		
		self._event_dispatcher = eventdispatcher.TRTEventDispatcher(controller=self)

		self._reel_info_list:list[trim_info.TRTTrimInfo] = []
		"""Data model list of individual clip trim info"""

		self._match_options  = match_options
		self._marker_options = marker_options

		# Setup main window controller
		self.set_trim_options(trim_options)

	def event_dispatcher(self) -> eventdispatcher.TRTEventDispatcher:
		"""Return the event dispatcher"""

		return self._event_dispatcher

	def register_window_handle(self, window_handle:object):

		self._event_dispatcher.register_window_handle(window_handle)

		self._main_widget.trim_options_controller().ffoa_input_controller().register_window_handle(window_handle)
		self._main_widget.trim_options_controller().lfoa_input_controller().register_window_handle(window_handle)

	def set_match_options(self, match_options:match_info.TRTLatestMatchOptions):
		"""Set the options for matching Latest Items"""

		logging.getLogger(__name__).debug("Setting match options to %s", match_options)

		self._match_options = match_options

	def match_options(self) -> match_info.TRTLatestMatchOptions:
		"""Get the Latest Item match options currently in use"""

		return self._match_options

	def set_trim_options(self, trim_options:trim_info.TRTTrimOptions):
		"""Set the trim options to be used"""

		self._main_widget.trim_options_controller().set_trim_options(trim_options)

	def marker_options(self) -> marker_info.TRTMarkerOptions:
		"""Get the currently used marker options"""

		return self._marker_options

	def set_marker_options(self, marker_options:marker_info.TRTMarkerOptions):
		"""Set the marker options to use"""

		self._marker_options = marker_options

	def trim_options(self) -> trim_info.TRTTrimOptions:
		"""The trim options currently in use"""

		return self._main_widget.trim_options_controller().trim_options()

	def main_window_widget(self) -> mainwidget.TRTMainWidget:

		return self._main_widget

	def add_trimmed_item_info(self, trimmed_item_info:trim_info.TRTTrimInfo):

		logging.getLogger(__name__).debug("Adding info for %s", trimmed_item_info.media_pool_name)

		self._reel_info_list.append(trimmed_item_info)
		
		try:
			self.refresh_total_runtime()
		
		except Exception as e:
		
			self._reel_info_list.pop()
			raise e
		
		self.add_timeline_info(trimmed_item_info)

	def remove_trimmed_item_index(self, index:int):
		"""Remove trimfo from list and tree"""

		self.set_busy("Removing...")

		try:
			self._main_widget.tree_results().tree().TakeTopLevelItem(index)
			del self._reel_info_list[index]
		except Exception as e:
			logging.getLogger(__name__).error("Strange error removing reel: %s", e, exc_info=True)

		self.refresh_total_runtime()

		self.set_ready(f"{len(self._reel_info_list)} Item{'' if len(self._reel_info_list) == 1 else 's'}")

	def refresh_total_runtime(self):
		"""Refresh TRT calculation"""

		trt = formatting.format_timecode_as_duration(
			sum(r.runtime_range.duration for r in self._reel_info_list)
		) if self._reel_info_list else None

		self._main_widget.summary_display().set_total_runtime(trt)

	def clear_all(self):

		logging.getLogger(__name__).info("Clearing reel info")

		self.set_busy("Clearing...")

		self._reel_info_list.clear()

		self.clear_trim_info()
		self._main_widget.summary_display().set_total_runtime()

		self.set_ready("Cleared")

	def add_latest_reels(self):
		
		logging.getLogger(__name__).info("Latest reels requested")

		if self._match_options.refresh_project:

			self.set_busy("Refreshing project...")
			select_reels.refresh_project(self._project_manager.GetCurrentProject().GetMediaPool())

		self.set_busy("Finding latest...")

		trim_options = self.main_window_widget().trim_options_controller().trim_options()
		status_messages = []

		latest_reels  = []
		skipped_reels = []

		try:
			latest_reels = select_reels.get_latest_from_project(self._project_manager.GetCurrentProject().GetMediaPool(), self._match_options)

		except Exception as e:
			
			logging.getLogger(__name__).error("Unable to find latest reels: %s", e, exc_info=True)
			status_messages.append(str(e))

		#print("Got latest reels", latest_reels)

		item_total = len(latest_reels)
		item_current = 0

		for clip in sorted(latest_reels, key=lambda n: formatting.format_string_for_natural_sort(n.GetName())):

			item_current += 1
			
			self.set_busy(f"Calculating trims ({item_current}/{item_total})...")

			try:
				self.add_trimmed_item_info(trim_info.TRTTrimInfo(clip, trim_options))

			except Exception as e:
				
				logging.getLogger(__name__).error("Error adding %s: %s", clip.GetName(), e, exc_info=True)
				skipped_reels.append((clip, str(e)))
				

		status_messages.append(f"{len(self._reel_info_list)} Item{'' if len(self._reel_info_list) == 1 else 's'}")

		if skipped_reels:
			status_messages.append(f"Skipped {len(skipped_reels)}")

		self.set_ready(", ".join(status_messages))

	def add_selected_reels(self):
		
		logging.getLogger(__name__).info("Selected reels requested")

		self.set_busy("Loading selected...")

		trim_options = self.main_window_widget().trim_options_controller().trim_options()

		trimmed_reels:list[trim_info.TRTTrimInfo] = []
		skipped_reels = []

		for clip in select_reels.get_selected_media_pool_items(self._project_manager.GetCurrentProject().GetMediaPool()):

			try:
				trimmed_reels.append(trim_info.TRTTrimInfo(clip, trim_options))

			except Exception as e:
				
				logging.getLogger(__name__).error("Error adding %s: %s", clip.GetName(), e, exc_info=True)
				skipped_reels.append((clip, str(e)))

		for trimmed_reel_info in sorted(trimmed_reels, key=lambda r: formatting.format_string_for_natural_sort(r.media_pool_name)):
			self.add_trimmed_item_info(trimmed_reel_info)

		status_messages = [f"{len(self._reel_info_list)} Item{'' if len(self._reel_info_list) == 1 else 's'}"]

		if skipped_reels:
			status_messages.append(f"Skipped {len(skipped_reels)}")

		self.set_ready(", ".join(status_messages))

	def remove_selected_trim_items(self):
		"""Handle key release events"""

		selected_rows = self._main_widget.tree_results().selected_rows()

		if not selected_rows:
			
			logging.getLogger(__name__).debug("Nothing selected to remove")
			return

		logging.getLogger(__name__).debug("Requesting to remove: %s", selected_rows)

		for idx in sorted([idx for idx,_ in selected_rows], reverse=True):
			self.remove_trimmed_item_index(idx)

	def focus_trim_item_in_media_pool(self, tree_item:object):
		"""Trim item was "activated," find it in MediaPool"""

		try:
			item_index = self._main_widget.tree_results().item_index(tree_item)
			trim_info = self._reel_info_list[item_index]

			select_reels.focus_media_pool_item(self._project_manager.GetCurrentProject().GetMediaPool(), trim_info.media_pool_item)

		except Exception as e:
			logging.getLogger(__name__).error("Error focusing media pool item: %s", e, exc_info=True)
		else:
			logging.getLogger(__name__).debug("Focused to %s in media pool", trim_info.media_pool_name)

	def export_results(self):
		"""Export results to a file or somethin'"""

		# NOTE: Just for now I'mma put this here...
		def format_trim_list_to_csv(trim_list:list[trim_info.TRTTrimInfo]) -> str:

			from io import StringIO
			import csv

			headers = ["Name", "Runtime", "LFOA", "Trimmed From Head", "Trimmed From Tail"]

			str_buffer = StringIO()

			csv_writer = csv.DictWriter(str_buffer, headers, lineterminator="\n")
			csv_writer.writeheader()

			for trim_info in trim_list:

				csv_writer.writerow({
					"Name":    trim_info.media_pool_name,
					"Runtime": formatting.format_timecode_as_duration(trim_info.runtime_range.duration),
					"LFOA":    trim_info.formatted_lfoa(),
					"Trimmed From Head": formatting.format_timecode_as_duration(trim_info.trimmed_from_head),
					"Trimmed From Tail": formatting.format_timecode_as_duration(trim_info.trimmed_from_tail),
				})

			return str_buffer.getvalue()
		
		import pathlib, re

		logging.getLogger(__name__).debug("Requesting file output location")

		save_project_path = str(pathlib.Path().home() / "Desktop")
		save_project_name = " Runtime List"

		try:
			save_project_name = re.sub(r"[^a-z0-9\-_ ]+", "_", self._project_manager.GetCurrentProject().GetName(), flags=re.I).strip() + save_project_name

		except Exception as e:
			logging.getLogger(__name__).debug("Error sanitizing project name: %s", e, exc_info=True)
			save_project_name = "My Cool" + save_project_name


		chosen_path = self._fusion.RequestFile(
			save_project_path,
			save_project_name,
			{
				"FReqB_Saving": True,				# Saving, not opening
				"FReqS_Filter": "CSV Files|*.csv"	# File type filter
			}
		)

		if not chosen_path:

			logging.getLogger(__name__).debug("User cancelled file selection")
			return
		
		logging.getLogger(__name__).debug("Writing results to path: %s", chosen_path)

		self.set_busy()

		try:
			trt = formatting.format_timecode_as_duration(sum(r.runtime_range.duration for r in self._reel_info_list)) if self._reel_info_list else "0:00"
			with open(chosen_path, "w", encoding="utf-8") as handle_export:

				print(format_trim_list_to_csv(self._reel_info_list), file=handle_export)
				print("Total Runtime: " + trt, file=handle_export)

		except Exception as e:
			logging.getLogger(__name__).error("Error writing results: %s", e, exc_info=True)
			self.set_ready("Error exporting!  See logs.")

		else:
			logging.getLogger(__name__).info("Succesfully wrote results to: %s", chosen_path)
			self.set_ready("CSV exported successfully")

	## NEW ###

	def set_busy(self, status_message:str|None=None):
		"""Set window state to busy"""

		self._main_widget._list_controls.set_enabled(False)
		self._main_widget.trim_options_controller().set_enabled(False)
		self._main_widget.export_button().Enabled = False

		if status_message is not None:
			self._main_widget.summary_display().set_status_message(status_message)

	def set_ready(self, status_message:str|None=None):
		"""Set window state to ready"""

		self._main_widget.trim_options_controller().set_enabled(True)

		# Enable export/clear buttons if the tree is populated
		tree_is_populated = not self._main_widget.tree_results().is_empty()
		self._main_widget.tree_list_controls().set_enabled(True, tree_is_populated)
		self._main_widget.export_button().Enabled = tree_is_populated

		if status_message is not None:
			self._main_widget.summary_display().set_status_message(status_message)
	
	def add_timeline_info(self, info:trim_info.TRTTrimInfo):
		"""Add reel info to the tree"""
		
		self._main_widget.tree_results().add_text_row([
			info.media_pool_name,
			formatting.format_timecode_as_duration(info.runtime_range.duration),
			info.formatted_lfoa(),
			formatting.format_timecode_as_duration(info.trimmed_from_head),
			formatting.format_timecode_as_duration(info.trimmed_from_tail),
		])

	def clear_trim_info(self):
		"""Clear all trim info"""
		
		self._main_widget.tree_results().clear()

	def set_key_state(self, key_state:keychanger.TRTKeyChangerStates):
		"""Set the current modifier key state"""

		print("set_key_state=", key_state)

		logging.getLogger(__name__).debug("Changing modifier key state to %s", key_state)
		self._key_changer.set_state(key_state)