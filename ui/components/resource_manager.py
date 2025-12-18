"""
Resource and Process Manager component.

Allows users to create, edit, and manage processes and resources.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable

from core.process_model import Process
from core.resource_model import Resource


class ResourceManager(ttk.Frame):
    """Component for managing processes and resources."""

    def __init__(self, master: tk.Misc, on_snapshot_change: Callable[[], None] | None = None) -> None:
        super().__init__(master)
        self.on_snapshot_change = on_snapshot_change
        self.processes: list[Process] = []
        self.resources: list[Resource] = []
        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create manager widgets."""
        # Notebook for tabs
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Processes tab
        processes_frame = ttk.Frame(notebook)
        notebook.add(processes_frame, text="Processes")

        # Processes list
        processes_list_frame = ttk.Frame(processes_frame)
        processes_list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        ttk.Label(processes_list_frame, text="Processes:", font=("Arial", 10, "bold")).pack(anchor=tk.W)

        self.processes_tree = ttk.Treeview(
            processes_list_frame,
            columns=("pid", "name", "priority"),
            show="headings",
            height=8,
        )
        self.processes_tree.heading("pid", text="PID")
        self.processes_tree.heading("name", text="Name")
        self.processes_tree.heading("priority", text="Priority")
        self.processes_tree.pack(fill=tk.BOTH, expand=True)

        # Process buttons
        process_btn_frame = ttk.Frame(processes_frame)
        process_btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(process_btn_frame, text="Add Process", command=self._add_process).pack(side=tk.LEFT, padx=2)
        ttk.Button(process_btn_frame, text="Edit Process", command=self._edit_process).pack(side=tk.LEFT, padx=2)
        ttk.Button(process_btn_frame, text="Delete Process", command=self._delete_process).pack(side=tk.LEFT, padx=2)

        # Resources tab
        resources_frame = ttk.Frame(notebook)
        notebook.add(resources_frame, text="Resources")

        # Resources list
        resources_list_frame = ttk.Frame(resources_frame)
        resources_list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        ttk.Label(resources_list_frame, text="Resources:", font=("Arial", 10, "bold")).pack(anchor=tk.W)

        self.resources_tree = ttk.Treeview(
            resources_list_frame,
            columns=("rid", "name", "instances", "preemptible"),
            show="headings",
            height=8,
        )
        self.resources_tree.heading("rid", text="RID")
        self.resources_tree.heading("name", text="Name")
        self.resources_tree.heading("instances", text="Instances")
        self.resources_tree.heading("preemptible", text="Preemptible")
        self.resources_tree.pack(fill=tk.BOTH, expand=True)

        # Resource buttons
        resource_btn_frame = ttk.Frame(resources_frame)
        resource_btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(resource_btn_frame, text="Add Resource", command=self._add_resource).pack(side=tk.LEFT, padx=2)
        ttk.Button(resource_btn_frame, text="Edit Resource", command=self._edit_resource).pack(side=tk.LEFT, padx=2)
        ttk.Button(resource_btn_frame, text="Delete Resource", command=self._delete_resource).pack(side=tk.LEFT, padx=2)

        # Allocations tab
        allocations_frame = ttk.Frame(notebook)
        notebook.add(allocations_frame, text="Allocations & Requests")

        info_label = ttk.Label(
            allocations_frame,
            text="Configure which processes hold/request which resources.\n"
            "Step 1: Add processes and resources in the tabs above.\n"
            "Step 2: Click 'Configure Allocations' to set holds and requests.",
            font=("Arial", 9),
            justify=tk.LEFT,
        )
        info_label.pack(pady=10, padx=10, anchor=tk.W)

        self.configure_btn = ttk.Button(
            allocations_frame,
            text="Configure Allocations",
            command=self._configure_allocations,
        )
        self.configure_btn.pack(pady=10)
        
        # Update button state based on prerequisites
        self._update_configure_button_state()

    def _add_process(self) -> None:
        """Add a new process."""
        dialog = ProcessDialog(self, title="Add Process")
        if dialog.result:
            self.processes.append(dialog.result)
            self._refresh_processes_list()
            self._notify_change()

    def _edit_process(self) -> None:
        """Edit selected process."""
        selection = self.processes_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a process to edit.")
            return

        item = self.processes_tree.item(selection[0])
        pid = item["values"][0]
        process = next((p for p in self.processes if p.pid == pid), None)
        if process:
            dialog = ProcessDialog(self, title="Edit Process", process=process)
            if dialog.result:
                idx = self.processes.index(process)
                self.processes[idx] = dialog.result
                self._refresh_processes_list()
                self._notify_change()

    def _delete_process(self) -> None:
        """Delete selected process."""
        selection = self.processes_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a process to delete.")
            return

        item = self.processes_tree.item(selection[0])
        pid = item["values"][0]
        self.processes = [p for p in self.processes if p.pid != pid]
        self._refresh_processes_list()
        self._notify_change()

    def _add_resource(self) -> None:
        """Add a new resource."""
        dialog = ResourceDialog(self, title="Add Resource")
        if dialog.result:
            self.resources.append(dialog.result)
            self._refresh_resources_list()
            self._notify_change()

    def _edit_resource(self) -> None:
        """Edit selected resource."""
        selection = self.resources_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a resource to edit.")
            return

        item = self.resources_tree.item(selection[0])
        rid = item["values"][0]
        resource = next((r for r in self.resources if r.rid == rid), None)
        if resource:
            dialog = ResourceDialog(self, title="Edit Resource", resource=resource)
            if dialog.result:
                idx = self.resources.index(resource)
                self.resources[idx] = dialog.result
                self._refresh_resources_list()
                self._notify_change()

    def _delete_resource(self) -> None:
        """Delete selected resource."""
        selection = self.resources_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a resource to delete.")
            return

        item = self.resources_tree.item(selection[0])
        rid = item["values"][0]
        self.resources = [r for r in self.resources if r.rid != rid]
        self._refresh_resources_list()
        self._notify_change()

    def _configure_allocations(self) -> None:
        """Open allocation configuration dialog."""
        if not self.processes:
            messagebox.showwarning("No Processes", "Please add at least one process before configuring allocations.")
            return
        if not self.resources:
            messagebox.showwarning("No Resources", "Please add at least one resource before configuring allocations.")
            return
        
        dialog = AllocationDialog(self, self.processes, self.resources)
        if dialog.result:
            # Update processes with new allocations/requests
            for pid, allocations, requests in dialog.result:
                process = next((p for p in self.processes if p.pid == pid), None)
                if process:
                    # Create updated process with new allocations
                    updated_process = Process(
                        pid=process.pid,
                        name=process.name,
                        priority=process.priority,
                        held_resources=allocations,
                        requested_resources=requests,
                    )
                    idx = self.processes.index(process)
                    self.processes[idx] = updated_process
            self._refresh_processes_list()
            self._notify_change()
            messagebox.showinfo("Success", "Allocations and requests updated successfully.")

    def _refresh_processes_list(self) -> None:
        """Refresh processes treeview."""
        for item in self.processes_tree.get_children():
            self.processes_tree.delete(item)
        for process in self.processes:
            # Show allocation/request summary
            held_summary = f"{len(process.held_resources)} resources" if process.held_resources else "None"
            self.processes_tree.insert(
                "",
                tk.END,
                values=(process.pid, process.name or "", process.priority or ""),
            )
        self._update_configure_button_state()

    def _refresh_resources_list(self) -> None:
        """Refresh resources treeview."""
        for item in self.resources_tree.get_children():
            self.resources_tree.delete(item)
        for resource in self.resources:
            self.resources_tree.insert(
                "",
                tk.END,
                values=(
                    resource.rid,
                    resource.name or "",
                    resource.total_instances,
                    "Yes" if resource.preemptible else "No",
                ),
            )
        self._update_configure_button_state()

    def _notify_change(self) -> None:
        """Notify parent of changes."""
        if self.on_snapshot_change:
            self.on_snapshot_change()

    def set_processes_and_resources(self, processes: list[Process], resources: list[Resource]) -> None:
        """Set processes and resources from external source."""
        self.processes = processes
        self.resources = resources
        self._refresh_processes_list()
        self._refresh_resources_list()

    def get_processes_and_resources(self) -> tuple[list[Process], list[Resource]]:
        """Get current processes and resources."""
        return self.processes, self.resources
    
    def _update_configure_button_state(self) -> None:
        """Update the Configure Allocations button state based on prerequisites."""
        if hasattr(self, 'configure_btn'):
            if self.processes and self.resources:
                self.configure_btn.config(state=tk.NORMAL)
            else:
                self.configure_btn.config(state=tk.DISABLED)


class ProcessDialog:
    """Dialog for creating/editing a process."""

    def __init__(self, parent: tk.Misc, title: str, process: Process | None = None) -> None:
        self.result: Process | None = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        # Fields
        ttk.Label(self.dialog, text="PID:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        pid_entry = ttk.Entry(self.dialog, width=20)
        pid_entry.grid(row=0, column=1, padx=5, pady=5)
        if process:
            pid_entry.insert(0, process.pid)
            pid_entry.config(state=tk.DISABLED)

        ttk.Label(self.dialog, text="Name:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        name_entry = ttk.Entry(self.dialog, width=20)
        name_entry.grid(row=1, column=1, padx=5, pady=5)
        if process:
            name_entry.insert(0, process.name or "")

        ttk.Label(self.dialog, text="Priority:").grid(row=2, column=0, padx=5, pady=5, sticky=tk.W)
        priority_entry = ttk.Entry(self.dialog, width=20)
        priority_entry.grid(row=2, column=1, padx=5, pady=5)
        if process:
            priority_entry.insert(0, str(process.priority) if process.priority else "")

        def save() -> None:
            pid = pid_entry.get().strip()
            if not pid:
                messagebox.showerror("Error", "PID is required.")
                return
            name = name_entry.get().strip() or None
            try:
                priority = int(priority_entry.get().strip()) if priority_entry.get().strip() else None
            except ValueError:
                priority = None

            self.result = Process(pid=pid, name=name, priority=priority)
            self.dialog.destroy()

        ttk.Button(self.dialog, text="Save", command=save).grid(row=3, column=0, columnspan=2, pady=10)
        ttk.Button(self.dialog, text="Cancel", command=self.dialog.destroy).grid(row=3, column=1, pady=10)

        self.dialog.wait_window()


class ResourceDialog:
    """Dialog for creating/editing a resource."""

    def __init__(self, parent: tk.Misc, title: str, resource: Resource | None = None) -> None:
        self.result: Resource | None = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        # Fields
        ttk.Label(self.dialog, text="RID:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        rid_entry = ttk.Entry(self.dialog, width=20)
        rid_entry.grid(row=0, column=1, padx=5, pady=5)
        if resource:
            rid_entry.insert(0, resource.rid)
            rid_entry.config(state=tk.DISABLED)

        ttk.Label(self.dialog, text="Name:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        name_entry = ttk.Entry(self.dialog, width=20)
        name_entry.grid(row=1, column=1, padx=5, pady=5)
        if resource:
            name_entry.insert(0, resource.name or "")

        ttk.Label(self.dialog, text="Total Instances:").grid(row=2, column=0, padx=5, pady=5, sticky=tk.W)
        instances_entry = ttk.Entry(self.dialog, width=20)
        instances_entry.grid(row=2, column=1, padx=5, pady=5)
        if resource:
            instances_entry.insert(0, str(resource.total_instances))

        preemptible_var = tk.BooleanVar()
        if resource:
            preemptible_var.set(resource.preemptible)
        ttk.Checkbutton(self.dialog, text="Preemptible", variable=preemptible_var).grid(
            row=3, column=0, columnspan=2, padx=5, pady=5
        )

        def save() -> None:
            rid = rid_entry.get().strip()
            if not rid:
                messagebox.showerror("Error", "RID is required.")
                return
            name = name_entry.get().strip() or None
            try:
                instances = int(instances_entry.get().strip() or "1")
            except ValueError:
                instances = 1

            self.result = Resource(rid=rid, name=name, total_instances=instances, preemptible=preemptible_var.get())
            self.dialog.destroy()

        ttk.Button(self.dialog, text="Save", command=save).grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(self.dialog, text="Cancel", command=self.dialog.destroy).grid(row=4, column=1, pady=10)

        self.dialog.wait_window()


class AllocationDialog:
    """Dialog for configuring process allocations and requests."""

    def __init__(
        self,
        parent: tk.Misc,
        processes: list[Process],
        resources: list[Resource],
    ) -> None:
        self.processes = processes
        self.resources = resources
        self.result: list[tuple[str, dict[str, int], dict[str, int]]] | None = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Configure Allocations & Requests")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        self.dialog.geometry("700x500")

        # Main frame with scrollbar
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Instructions
        ttk.Label(
            main_frame,
            text="Configure which resources each process holds and requests:",
            font=("Arial", 10, "bold"),
        ).pack(anchor=tk.W, pady=5)

        # Scrollable frame for process configurations
        canvas = tk.Canvas(main_frame, height=350)
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Store allocation/request entries per process
        self.entries: dict[str, dict[str, tuple[ttk.Entry, ttk.Entry]]] = {}

        row = 0
        for process in self.processes:
            # Process header
            process_frame = ttk.LabelFrame(scrollable_frame, text=f"Process: {process.pid}")
            process_frame.grid(row=row, column=0, columnspan=3, sticky=tk.W + tk.E, padx=5, pady=5)
            row += 1

            # Headers
            ttk.Label(process_frame, text="Resource", font=("Arial", 9, "bold")).grid(
                row=0, column=0, padx=5, pady=2
            )
            ttk.Label(process_frame, text="Holds", font=("Arial", 9, "bold")).grid(
                row=0, column=1, padx=5, pady=2
            )
            ttk.Label(process_frame, text="Requests", font=("Arial", 9, "bold")).grid(
                row=0, column=2, padx=5, pady=2
            )

            # Resource rows
            self.entries[process.pid] = {}
            for idx, resource in enumerate(self.resources, start=1):
                ttk.Label(process_frame, text=resource.rid).grid(
                    row=idx, column=0, padx=5, pady=2, sticky=tk.W
                )

                # Held instances entry
                held_entry = ttk.Entry(process_frame, width=10)
                held_entry.grid(row=idx, column=1, padx=5, pady=2)
                held_value = process.held_resources.get(resource.rid, 0)
                if held_value > 0:
                    held_entry.insert(0, str(held_value))

                # Requested instances entry
                req_entry = ttk.Entry(process_frame, width=10)
                req_entry.grid(row=idx, column=2, padx=5, pady=2)
                req_value = process.requested_resources.get(resource.rid, 0)
                if req_value > 0:
                    req_entry.insert(0, str(req_value))

                self.entries[process.pid][resource.rid] = (held_entry, req_entry)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        def save() -> None:
            # Validate allocations don't exceed resource capacity
            resource_totals: dict[str, int] = {r.rid: r.total_instances for r in self.resources}
            total_allocated: dict[str, int] = {rid: 0 for rid in resource_totals}
            
            result = []
            for process in self.processes:
                allocations: dict[str, int] = {}
                requests: dict[str, int] = {}
                
                for rid, (held_entry, req_entry) in self.entries[process.pid].items():
                    # Parse held instances
                    held_text = held_entry.get().strip()
                    if held_text:
                        try:
                            held_count = int(held_text)
                            if held_count < 0:
                                messagebox.showerror("Invalid Input", f"Allocation count cannot be negative for {rid}.")
                                return
                            if held_count > 0:
                                allocations[rid] = held_count
                                total_allocated[rid] = total_allocated.get(rid, 0) + held_count
                        except ValueError:
                            messagebox.showerror("Invalid Input", f"Please enter a valid number for {rid} allocation.")
                            return
                    
                    # Parse requested instances
                    req_text = req_entry.get().strip()
                    if req_text:
                        try:
                            req_count = int(req_text)
                            if req_count < 0:
                                messagebox.showerror("Invalid Input", f"Request count cannot be negative for {rid}.")
                                return
                            if req_count > 0:
                                requests[rid] = req_count
                        except ValueError:
                            messagebox.showerror("Invalid Input", f"Please enter a valid number for {rid} request.")
                            return
                
                result.append((process.pid, allocations, requests))
            
            # Check if allocations exceed resource capacity
            for rid, total in total_allocated.items():
                if total > resource_totals[rid]:
                    messagebox.showerror(
                        "Invalid Allocation",
                        f"Total allocations for {rid} ({total}) exceed available instances ({resource_totals[rid]}).",
                    )
                    return
            
            self.result = result
            self.dialog.destroy()

        ttk.Button(button_frame, text="Save All", command=save).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy).pack(side=tk.LEFT, padx=5)

        self.dialog.wait_window()

