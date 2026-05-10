/**
 * Meeting Notes Management System - IMPROVED
 * - Custom modal management (no Bootstrap modal issues)
 * - Global event delegation for all buttons
 * - Proper z-index management
 * - Clean backdrop handling
 */

class ModalManager {
    constructor() {
        this.modals = {};
        this.currentModal = null;
        this.backdropElement = null;
    }

    createBackdrop() {
        if (!this.backdropElement) {
            this.backdropElement = document.createElement('div');
            this.backdropElement.className = 'custom-modal-backdrop';
            this.backdropElement.style.cssText = `
                display: none;
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background-color: rgba(0, 0, 0, 0.5);
                z-index: 1040;
            `;
            this.backdropElement.addEventListener('click', () => this.hideCurrentModal());
            document.body.appendChild(this.backdropElement);
        }
        return this.backdropElement;
    }

    registerModal(elementId) {
        const element = document.getElementById(elementId);
        if (!element) {
            console.warn(`Modal element not found: ${elementId}`);
            return;
        }

        this.modals[elementId] = {
            element: element,
            isVisible: false
        };

        element.style.cssText += `
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            z-index: 1050;
            max-height: 90vh;
            overflow-y: auto;
            display: none;
        `;

        // Add close button listener if exists
        const closeBtn = element.querySelector('[data-bs-dismiss="modal"], .btn-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', (e) => {
                e.preventDefault();
                this.hideModal(elementId);
            });
        }
    }

    showModal(elementId) {
        this.createBackdrop();
        const modal = this.modals[elementId];
        
        if (!modal) {
            console.warn(`Modal not registered: ${elementId}`);
            return;
        }

        // Hide current modal if exists
        if (this.currentModal && this.currentModal !== elementId) {
            this.hideModal(this.currentModal);
        }

        modal.element.style.display = 'block';
        this.backdropElement.style.display = 'block';
        modal.isVisible = true;
        this.currentModal = elementId;

        // Add scroll lock
        document.body.style.overflow = 'hidden';

        // Trigger show event
        modal.element.dispatchEvent(new Event('shown.bs.modal'));
    }

    hideModal(elementId) {
        const modal = this.modals[elementId];
        
        if (!modal) {
            console.warn(`Modal not registered: ${elementId}`);
            return;
        }

        modal.element.style.display = 'none';
        modal.isVisible = false;

        // Only hide backdrop if no modals are visible
        if (!Object.values(this.modals).some(m => m.isVisible)) {
            if (this.backdropElement) {
                this.backdropElement.style.display = 'none';
            }
            document.body.style.overflow = '';
        }

        if (this.currentModal === elementId) {
            this.currentModal = null;
        }

        // Trigger hide event
        modal.element.dispatchEvent(new Event('hidden.bs.modal'));
    }

    hideCurrentModal() {
        if (this.currentModal) {
            this.hideModal(this.currentModal);
        }
    }

    isModalVisible(elementId) {
        const modal = this.modals[elementId];
        return modal ? modal.isVisible : false;
    }
}

class MeetingNotesManager {
    constructor() {
        this.apiBaseUrl = '/api';
        this.currentView = 'list';
        this.currentFilters = {
            status: '',
            priority: '',
            tags: [],
            search: ''
        };
        this.allTags = [];
        this.allNotes = [];
        this.currentNoteId = null;
        
        // Initialize Bootstrap modals
        this.modals = {
            meetingNoteModal: null,
            meetingNoteDetailModal: null,
            shareNoteModal: null
        };

        this.init();
    }

    init() {
        this.setupModals();
        this.attachGlobalEventDelegation();
        this.loadMeetingTags();
        this.loadMeetingNotes();
    }

    setupModals() {
        // Initialize Bootstrap Modal instances
        this.modals.meetingNoteModal = new bootstrap.Modal(document.getElementById('meetingNoteModal'));
        this.modals.meetingNoteDetailModal = new bootstrap.Modal(document.getElementById('meetingNoteDetailModal'));
        this.modals.shareNoteModal = new bootstrap.Modal(document.getElementById('shareNoteModal'));
    }

    attachGlobalEventDelegation() {
        // Single global click handler using event delegation
        document.addEventListener('click', (e) => this.handleGlobalClick(e), true);

        // Filter controls
        document.getElementById('meeting-notes-search')?.addEventListener('input', (e) => {
            this.currentFilters.search = e.target.value;
            this.applyFilters();
        });

        document.getElementById('meeting-status-filter')?.addEventListener('change', (e) => {
            this.currentFilters.status = e.target.value;
            this.applyFilters();
        });

        document.getElementById('meeting-priority-filter')?.addEventListener('change', (e) => {
            this.currentFilters.priority = e.target.value;
            this.applyFilters();
        });

        document.getElementById('meeting-tags-filter')?.addEventListener('change', (e) => {
            this.currentFilters.tags = Array.from(e.target.selectedOptions, option => option.value);
            this.applyFilters();
        });

        document.getElementById('reset-filters-btn')?.addEventListener('click', () => this.resetFilters());

        // View toggle buttons
        document.querySelectorAll('.view-toggle button').forEach(btn => {
            btn.addEventListener('click', (e) => {
                document.querySelectorAll('.view-toggle button').forEach(b => b.classList.remove('active'));
                e.target.closest('button').classList.add('active');
                this.currentView = e.target.closest('button').getAttribute('data-view');
                this.renderMeetingNotes();
            });
        });

        // Modal form submission
        const form = document.getElementById('meeting-note-form');
        if (form) {
            form.addEventListener('submit', (e) => {
                e.preventDefault();
                this.saveMeetingNote();
            });
        }
    }

    handleGlobalClick(e) {
        // Close buttons in modals
        if (e.target.closest('.btn-close') || e.target.closest('[data-bs-dismiss="modal"]')) {
            e.preventDefault();
            e.stopPropagation();
            // Find which modal contains this button and close it
            const modal = e.target.closest('.modal');
            if (modal && this.modals[modal.id]) {
                this.modals[modal.id].hide();
            }
            return;
        }

        // Add Meeting Note Button
        if (e.target.closest('#add-meeting-note-btn') || e.target.closest('#empty-state-add-btn')) {
            e.preventDefault();
            e.stopPropagation();
            this.openNewNoteModal();
            return;
        }

        // Save Meeting Note Button
        if (e.target.closest('#save-meeting-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            this.saveMeetingNote();
            return;
        }

        // Edit Note Button (in detail modal)
        if (e.target.closest('#edit-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            this.editNote();
            return;
        }

        // Delete Note Button (in detail modal)
        if (e.target.closest('#delete-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            this.deleteNote();
            return;
        }

        // Share Note Button
        if (e.target.closest('#share-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            this.shareNote();
            return;
        }

        // Copy Link Button
        if (e.target.closest('#copy-link-btn')) {
            e.preventDefault();
            e.stopPropagation();
            this.copyShareLink(e.target);
            return;
        }

        // View Note Button (from list/grid/timeline)
        if (e.target.closest('.view-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            const noteId = e.target.closest('[data-note-id]').getAttribute('data-note-id');
            this.viewNote(noteId);
            return;
        }

        // Edit Note Button (from list/grid/timeline)
        if (e.target.closest('.edit-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            const noteId = e.target.closest('[data-note-id]').getAttribute('data-note-id');
            this.editNoteWithId(noteId);
            return;
        }

        // Delete Note Button (from list/grid/timeline)
        if (e.target.closest('.delete-note-btn')) {
            e.preventDefault();
            e.stopPropagation();
            const noteId = e.target.closest('[data-note-id]').getAttribute('data-note-id');
            this.deleteNoteWithId(noteId);
            return;
        }

        // Status Toggle Button
        if (e.target.closest('.status-toggle-btn')) {
            e.preventDefault();
            e.stopPropagation();
            const noteId = e.target.closest('[data-note-id]').getAttribute('data-note-id');
            this.toggleNoteStatus(noteId);
            return;
        }

        // Tag Selection in Modal
        if (e.target.closest('.meeting-tag-chip')) {
            e.preventDefault();
            e.stopPropagation();
            const chip = e.target.closest('.meeting-tag-chip');
            this.toggleTagSelection(chip);
            return;
        }
    }

    /**
     * Load all meeting tags from the API
     * FIXED: Proper response validation for paginated API responses
     */
    async loadMeetingTags() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/meeting-tags/`, {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Accept': 'application/json'
                }
            });

            if (response.status === 401) {
                console.warn('Session expired. Please log in again.');
                this.allTags = [];
                return;
            }

            if (!response.ok) {
                console.error(`API error: ${response.status}`);
                this.allTags = [];
                return;
            }

            let data = await response.json();
            console.debug('Tags API response:', data);

            // Handle paginated response format
            if (data && data.results) {
                this.allTags = Array.isArray(data.results) ? data.results : [];
            } else if (Array.isArray(data)) {
                this.allTags = data;
            } else {
                console.warn('Unexpected tags response format:', data);
                this.allTags = [];
            }

            console.debug(`Loaded ${this.allTags.length} tags`);
            this.populateTagFilters();
            this.populateTagSelectors();
        } catch (error) {
            console.error('Error loading meeting tags:', error);
            this.showNotification('Error loading tags', 'danger');
            this.allTags = [];
        }
    }

    /**
     * Load meeting notes from the API
     * FIXED: Proper response validation for paginated API responses
     */
    async loadMeetingNotes(filters = {}) {
        this.showLoading(true);

        try {
            let url = `${this.apiBaseUrl}/meeting-notes/?`;
            const params = new URLSearchParams();

            if (filters.status) params.append('status', filters.status);
            if (filters.priority) params.append('priority', filters.priority);
            if (filters.search) params.append('search', filters.search);
            if (filters.tags && filters.tags.length > 0) {
                filters.tags.forEach(tag => params.append('tags', tag));
            }

            url += params.toString();

            const response = await fetch(url, {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Accept': 'application/json'
                }
            });

            if (response.status === 401) {
                console.warn('Session expired. Please log in again.');
                this.allNotes = [];
                this.renderMeetingNotes();
                return;
            }

            if (!response.ok) {
                console.error(`API error: ${response.status}`);
                this.allNotes = [];
                this.renderMeetingNotes();
                return;
            }

            let data = await response.json();
            console.debug('Notes API response:', data);

            // Handle paginated response format
            if (data && data.results) {
                this.allNotes = Array.isArray(data.results) ? data.results : [];
            } else if (Array.isArray(data)) {
                this.allNotes = data;
            } else {
                console.warn('Unexpected notes response format:', data);
                this.allNotes = [];
            }

            console.debug(`Loaded ${this.allNotes.length} notes`);
            this.renderMeetingNotes();
        } catch (error) {
            console.error('Error loading meeting notes:', error);
            this.showNotification('Error loading meeting notes', 'danger');
            this.allNotes = [];
            this.renderMeetingNotes();
        } finally {
            this.showLoading(false);
        }
    }

    /**
     * Render meeting notes based on current view
     */
    renderMeetingNotes() {
        const container = document.getElementById('meeting-notes-list');
        const emptyState = document.getElementById('meeting-notes-empty');

        if (!container) return;

        if (!Array.isArray(this.allNotes) || this.allNotes.length === 0) {
            container.innerHTML = '';
            if (emptyState) emptyState.style.display = 'block';
            return;
        }

        if (emptyState) emptyState.style.display = 'none';

        switch (this.currentView) {
            case 'grid':
                container.innerHTML = this.renderGridView();
                break;
            case 'timeline':
                container.innerHTML = this.renderTimelineView();
                break;
            case 'list':
            default:
                container.innerHTML = this.renderListView();
                break;
        }

        // Event delegation handles all button clicks - no need to attach listeners
    }

    /**
     * Render notes in list view
     */
    renderListView() {
        return this.allNotes.map(note => `
            <div class="meeting-note-card priority-${note.priority}" data-note-id="${note.id}">
                <div class="row align-items-start">
                    <div class="col-md-8">
                        <div class="d-flex align-items-center gap-2 mb-2">
                            <h5 class="mb-0">${this.escapeHtml(note.title)}</h5>
                            <span class="badge bg-${this.getStatusBadgeColor(note.status)}">${note.status_display}</span>
                            <span class="badge bg-${this.getPriorityBadgeColor(note.priority)}">${note.priority_display}</span>
                        </div>
                        <p class="text-muted mb-2">
                            <i class="bi bi-calendar-event"></i> ${this.formatDate(note.meeting_date)}
                            ${note.meeting_time ? `<span class="ms-3"><i class="bi bi-clock"></i> ${note.meeting_time}</span>` : ''}
                            ${note.location ? `<span class="ms-3"><i class="bi bi-geo-alt"></i> ${this.escapeHtml(note.location)}</span>` : ''}
                        </p>
                        ${this.renderTagsBadges(note.tags)}
                        <small class="text-muted">Created: ${this.formatDateTime(note.created_at)}</small>
                    </div>
                    <div class="col-md-4 text-end">
                        <div class="btn-group btn-group-sm">
                            <button class="btn btn-outline-primary view-note-btn" title="View">
                                <i class="bi bi-eye"></i>
                            </button>
                            <button class="btn btn-outline-secondary edit-note-btn" title="Edit">
                                <i class="bi bi-pencil"></i>
                            </button>
                            <button class="btn btn-outline-info status-toggle-btn" title="Toggle Status">
                                <i class="bi bi-check-circle"></i>
                            </button>
                            <button class="btn btn-outline-danger delete-note-btn" title="Delete">
                                <i class="bi bi-trash"></i>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    }

    /**
     * Render notes in grid view
     */
    renderGridView() {
        return `
            <div class="row g-3">
                ${this.allNotes.map(note => `
                    <div class="col-md-4">
                        <div class="card h-100 border-${this.getPriorityColor(note.priority)}" data-note-id="${note.id}">
                            <div class="card-body">
                                <div class="d-flex justify-content-between align-items-start mb-2">
                                    <h6 class="card-title">${this.escapeHtml(note.title)}</h6>
                                    <span class="badge bg-${this.getStatusBadgeColor(note.status)}">${note.status_display}</span>
                                </div>
                                <p class="card-text text-muted small">
                                    <i class="bi bi-calendar"></i> ${this.formatDate(note.meeting_date)}
                                </p>
                                <div class="mb-3">
                                    ${this.renderTagsBadges(note.tags, true)}
                                </div>
                                <div class="priority-indicator mb-2">
                                    <span class="badge bg-${this.getPriorityBadgeColor(note.priority)}">${note.priority_display}</span>
                                </div>
                                <div class="btn-group btn-group-sm w-100">
                                    <button class="btn btn-sm btn-outline-primary view-note-btn flex-fill">
                                        <i class="bi bi-eye"></i>
                                    </button>
                                    <button class="btn btn-sm btn-outline-secondary edit-note-btn flex-fill">
                                        <i class="bi bi-pencil"></i>
                                    </button>
                                    <button class="btn btn-sm btn-outline-danger delete-note-btn flex-fill">
                                        <i class="bi bi-trash"></i>
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    }

    /**
     * Render notes in timeline view
     */
    renderTimelineView() {
        // Group notes by date
        const grouped = {};
        this.allNotes.forEach(note => {
            const date = note.meeting_date;
            if (!grouped[date]) grouped[date] = [];
            grouped[date].push(note);
        });

        return `
            <div class="timeline">
                ${Object.entries(grouped)
                .sort(([dateA], [dateB]) => new Date(dateB) - new Date(dateA))
                .map(([date, notes]) => `
                        <div class="timeline-group mb-4">
                            <div class="timeline-date mb-3">
                                <h6 class="text-primary">${this.formatDate(date)}</h6>
                            </div>
                            ${notes.map(note => `
                                <div class="timeline-item ps-4 pb-3" data-note-id="${note.id}">
                                    <div class="timeline-marker position-absolute start-0" style="width: 20px; height: 20px; background: #4ECDC4; border-radius: 50%; margin-top: 2px;"></div>
                                    <div class="card border-0 shadow-sm">
                                        <div class="card-body">
                                            <h6 class="card-title">${this.escapeHtml(note.title)}</h6>
                                            <p class="card-text text-muted small mb-2">${note.status_display} â¢ ${note.priority_display}</p>
                                            ${this.renderTagsBadges(note.tags)}
                                            <div class="mt-3">
                                                <button class="btn btn-sm btn-primary view-note-btn">View</button>
                                                <button class="btn btn-sm btn-secondary edit-note-btn">Edit</button>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    `).join('')}
            </div>
        `;
    }

    /**
     * Tag selection toggle helper
     */
    toggleTagSelection(chip) {
        const isSelected = chip.classList.toggle('selected');
        const checkIcon = chip.querySelector('.check-icon');
        const tagId = parseInt(chip.getAttribute('data-tag-id'));
        const tagColor = this.allTags.find(t => t.id === tagId)?.color || '#4ECDC4';

        if (isSelected) {
            // Selected state - solid background with white text
            chip.style.backgroundColor = tagColor;
            chip.style.borderColor = tagColor;
            chip.style.color = 'white';
            chip.style.fontWeight = '600';
            chip.style.transform = 'scale(1.05)';
            chip.style.boxShadow = `0 2px 8px ${tagColor}40`;
            if (checkIcon) checkIcon.style.display = 'inline';
        } else {
            // Unselected state - light background with colored text
            chip.style.backgroundColor = `${tagColor}20`;
            chip.style.borderColor = tagColor;
            chip.style.color = tagColor;
            chip.style.fontWeight = '500';
            chip.style.transform = 'scale(1)';
            chip.style.boxShadow = 'none';
            if (checkIcon) checkIcon.style.display = 'none';
        }
    }

    /**
     * Open new note modal with form reset and today's date
     */
    openNewNoteModal() {
        this.currentNoteId = null;
        
        // Reset form
        const form = document.getElementById('meeting-note-form');
        if (form) form.reset();
        
        // Set title
        const titleEl = document.getElementById('meetingNoteModalTitle');
        if (titleEl) titleEl.textContent = 'New Meeting Note';
        
        // Set today's date
        const dateEl = document.getElementById('meeting-date');
        if (dateEl) {
            const today = new Date();
            dateEl.valueAsDate = today;
        }

        // Reset CKEDITOR instances
        if (typeof CKEDITOR !== 'undefined') {
            for (let instance in CKEDITOR.instances) {
                CKEDITOR.instances[instance].setData('');
            }
        }

        // Reset tag selections
        document.querySelectorAll('.meeting-tag-chip').forEach(chip => {
            chip.classList.remove('selected');
            const tagColor = this.allTags.find(t => t.id === parseInt(chip.getAttribute('data-tag-id')))?.color || '#4ECDC4';
            chip.style.backgroundColor = `${tagColor}20`;
            chip.style.borderColor = tagColor;
            chip.style.color = tagColor;
            const checkIcon = chip.querySelector('.check-icon');
            if (checkIcon) checkIcon.style.display = 'none';
        });

        // Show modal
        this.modals.meetingNoteModal.show();
    }

    /**
     * Save meeting note (create or update)
     */
    async saveMeetingNote() {
        try {
            const formData = this.getFormData();

            if (!formData.title || !formData.meeting_date) {
                this.showNotification('Please fill in all required fields', 'warning');
                return;
            }

            const method = this.currentNoteId ? 'PATCH' : 'POST';
            const url = this.currentNoteId
                ? `${this.apiBaseUrl}/meeting-notes/${this.currentNoteId}/`
                : `${this.apiBaseUrl}/meeting-notes/`;

            const response = await fetch(url, {
                method: method,
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify(formData)
            });

            if (response.status === 401) {
                this.showNotification('Session expired. Please log in again.', 'danger');
                return;
            }

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to save meeting note');
            }

            const savedNote = await response.json();

            this.showNotification(
                this.currentNoteId ? 'Meeting note updated successfully' : 'Meeting note created successfully',
                'success'
            );

            // Hide modal using Bootstrap
            this.modals.meetingNoteModal.hide();
            
            // Reload notes
            this.loadMeetingNotes(this.currentFilters);
        } catch (error) {
            console.error('Error saving meeting note:', error);
            this.showNotification(error.message || 'Error saving meeting note', 'danger');
        }
    }

    /**
     * Get form data
     */
    getFormData() {
        let content = document.getElementById('meeting-content').value;
        if (typeof CKEDITOR !== 'undefined' && CKEDITOR.instances['meeting-content']) {
            content = CKEDITOR.instances['meeting-content'].getData();
        }

        return {
            title: document.getElementById('meeting-title').value,
            meeting_date: document.getElementById('meeting-date').value,
            meeting_time: document.getElementById('meeting-time').value,
            location: document.getElementById('meeting-location').value,
            attendees: document.getElementById('meeting-attendees').value,
            agenda: document.getElementById('meeting-agenda').value,
            content: content,
            action_items: document.getElementById('meeting-action-items').value,
            decisions: document.getElementById('meeting-decisions').value,
            priority: document.getElementById('meeting-priority').value,
            is_confidential: document.getElementById('meeting-confidential').checked,
            allow_sharing: document.getElementById('meeting-allow-share').checked,
            tag_ids: Array.from(document.querySelectorAll('.meeting-tag-chip.selected'))
                .map(el => el.getAttribute('data-tag-id'))
                .filter(id => id)
        };
    }

    /**
     * View meeting note details
     */
    async viewNote(noteId) {
        try {
            const response = await fetch(`${this.apiBaseUrl}/meeting-notes/${noteId}/`, {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Accept': 'application/json'
                }
            });

            if (response.status === 401) {
                this.showNotification('Session expired. Please log in again.', 'danger');
                return;
            }

            if (!response.ok) throw new Error('Failed to load note details');

            const note = await response.json();
            this.currentNoteId = noteId;

            const attendeesList = note.attendees ? note.attendees.split(',').map(a => a.trim()) : [];
            const actionItemsList = note.action_items ? note.action_items.split('\n').filter(a => a.trim()) : [];

            const detailHtml = `
                <div class="meeting-note-detail">
                    <h5 class="mb-3">${this.escapeHtml(note.title)}</h5>
                    
                    <div class="row mb-4">
                        <div class="col-md-6">
                            <p><strong>Date:</strong> ${this.formatDate(note.meeting_date)}</p>
                            ${note.meeting_time ? `<p><strong>Time:</strong> ${note.meeting_time}</p>` : ''}
                            ${note.location ? `<p><strong>Location:</strong> ${this.escapeHtml(note.location)}</p>` : ''}
                        </div>
                        <div class="col-md-6">
                            <p><strong>Status:</strong> <span class="badge bg-${this.getStatusBadgeColor(note.status)}">${note.status_display}</span></p>
                            <p><strong>Priority:</strong> <span class="badge bg-${this.getPriorityBadgeColor(note.priority)}">${note.priority_display}</span></p>
                        </div>
                    </div>

                    ${note.attendees ? `
                        <div class="mb-4">
                            <h6>Attendees</h6>
                            <p>${note.attendees_list.map(a => `<span class="badge bg-light text-dark">${this.escapeHtml(a)}</span>`).join(' ')}</p>
                        </div>
                    ` : ''}

                    ${note.agenda ? `
                        <div class="mb-4">
                            <h6>Agenda</h6>
                            <p>${this.escapeHtml(note.agenda).replace(/\n/g, '<br>')}</p>
                        </div>
                    ` : ''}

                    ${note.content ? `
                        <div class="mb-4">
                            <h6>Notes</h6>
                            <div class="bg-light p-3 rounded">${note.content}</div>
                        </div>
                    ` : ''}

                    ${note.action_items_list && note.action_items_list.length > 0 ? `
                        <div class="mb-4">
                            <h6>Action Items</h6>
                            <ul>
                                ${note.action_items_list.map(item => `<li>${this.escapeHtml(item)}</li>`).join('')}
                            </ul>
                        </div>
                    ` : ''}

                    ${note.decisions ? `
                        <div class="mb-4">
                            <h6>Key Decisions</h6>
                            <p>${this.escapeHtml(note.decisions).replace(/\n/g, '<br>')}</p>
                        </div>
                    ` : ''}

                    ${note.tags && note.tags.length > 0 ? `
                        <div class="mb-4">
                            <h6>Tags</h6>
                            ${this.renderTagsBadges(note.tags)}
                        </div>
                    ` : ''}

                    ${note.attachments && note.attachments.length > 0 ? `
                        <div class="mb-4">
                            <h6>Attachments</h6>
                            <div class="list-group list-group-sm">
                                ${note.attachments.map(att => `
                                    <a href="${att.file_url}" class="list-group-item list-group-item-action" download>
                                        <i class="bi bi-file"></i> ${this.escapeHtml(att.name)} (${att.file_size}KB)
                                    </a>
                                `).join('')}
                            </div>
                        </div>
                    ` : ''}

                    <small class="text-muted">
                        Created: ${this.formatDateTime(note.created_at)}<br>
                        Last updated: ${this.formatDateTime(note.updated_at)}
                    </small>
                </div>
            `;

            document.getElementById('detailNoteTitle').textContent = note.title;
            const detailContainer = document.getElementById('meeting-note-detail');
            detailContainer.innerHTML = detailHtml;
            detailContainer.dataset.noteId = noteId;

            // Show detail modal using custom modal manager
            this.modals.meetingNoteDetailModal.show();
        } catch (error) {
            console.error('Error loading note details:', error);
            this.showNotification('Error loading note details', 'danger');
        }
    }

    /**
     * Edit note from detail modal (button in detail modal)
     */
    editNote() {
        if (!this.currentNoteId) {
            this.showNotification('Error: No note selected', 'warning');
            return;
        }
        this.editNoteWithId(this.currentNoteId);
    }

    /**
     * Edit note - Loads note data, closes detail modal, opens edit modal
     */
    async editNoteWithId(noteId) {
        try {
            const response = await fetch(`${this.apiBaseUrl}/meeting-notes/${noteId}/`, {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Accept': 'application/json'
                }
            });

            if (response.status === 401) {
                this.showNotification('Session expired. Please log in again.', 'danger');
                return;
            }

            if (!response.ok) throw new Error('Failed to load note for editing');

            const note = await response.json();
            this.currentNoteId = noteId;

            // Populate form
            document.getElementById('meeting-title').value = note.title;
            document.getElementById('meeting-date').value = note.meeting_date;
            document.getElementById('meeting-time').value = note.meeting_time || '';
            document.getElementById('meeting-location').value = note.location;
            document.getElementById('meeting-attendees').value = note.attendees;
            document.getElementById('meeting-priority').value = note.priority;
            document.getElementById('meeting-confidential').checked = note.is_confidential;
            document.getElementById('meeting-allow-share').checked = note.allow_sharing;

            // Set CKEditor content
            if (typeof CKEDITOR !== 'undefined' && CKEDITOR.instances['meeting-content']) {
                CKEDITOR.instances['meeting-content'].setData(note.content);
            } else {
                document.getElementById('meeting-content').value = note.content;
            }

            document.getElementById('meeting-agenda').value = note.agenda;
            document.getElementById('meeting-action-items').value = note.action_items;
            document.getElementById('meeting-decisions').value = note.decisions;

            // Set tags
            document.querySelectorAll('.meeting-tag-chip').forEach(chip => {
                chip.classList.remove('selected');
                const tagId = parseInt(chip.getAttribute('data-tag-id'));
                if (note.tags.some(tag => tag.id === tagId)) {
                    chip.classList.add('selected');
                    const tagColor = this.allTags.find(t => t.id === tagId)?.color || '#4ECDC4';
                    chip.style.backgroundColor = tagColor;
                    chip.style.borderColor = tagColor;
                    chip.style.color = 'white';
                    const checkIcon = chip.querySelector('.check-icon');
                    if (checkIcon) checkIcon.style.display = 'inline';
                } else {
                    const tagColor = this.allTags.find(t => t.id === tagId)?.color || '#4ECDC4';
                    chip.style.backgroundColor = `${tagColor}20`;
                    chip.style.borderColor = tagColor;
                    chip.style.color = tagColor;
                    const checkIcon = chip.querySelector('.check-icon');
                    if (checkIcon) checkIcon.style.display = 'none';
                }
            });

            document.getElementById('meetingNoteModalTitle').textContent = 'Edit Meeting Note';

            // Close detail modal and open edit modal using custom modal manager
            this.modals.meetingNoteDetailModal.hide();
            this.modals.meetingNoteModal.show();
        } catch (error) {
            console.error('Error loading note for editing:', error);
            this.showNotification('Error loading note', 'danger');
        }
    }

    /**
     * Delete note from detail modal (button in detail modal) - Shows confirmation
     */
    async deleteNote() {
        if (!this.currentNoteId) {
            this.showNotification('Error: No note selected', 'warning');
            return;
        }

        if (!confirm('Are you sure you want to delete this note? This action cannot be undone.')) {
            return;
        }

        this.performDelete(this.currentNoteId);
    }

    /**
     * Delete note from list view
     */
    async deleteNoteWithId(noteId) {
        if (!confirm('Are you sure you want to delete this note? This action cannot be undone.')) {
            return;
        }

        this.performDelete(noteId);
    }

    /**
     * Perform the actual deletion
     */
    async performDelete(noteId) {
        try {
            const response = await fetch(`${this.apiBaseUrl}/meeting-notes/${noteId}/`, {
                method: 'DELETE',
                credentials: 'same-origin',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });

            if (response.status === 401) {
                this.showNotification('Session expired. Please log in again.', 'danger');
                return;
            }

            if (!response.ok) throw new Error('Failed to delete note');

            this.showNotification('Meeting note deleted successfully', 'success');

            // Close any open modals
            this.modals.meetingNoteDetailModal.hide();
            this.modals.meetingNoteModal.hide();

            // Reload notes
            this.loadMeetingNotes(this.currentFilters);
        } catch (error) {
            console.error('Error deleting note:', error);
            this.showNotification('Error deleting note', 'danger');
        }
    }

    /**
     * Share meeting note
     */
    async shareNote() {
        if (!this.currentNoteId) {
            this.showNotification('Error: No note selected', 'warning');
            return;
        }

        try {
            const response = await fetch(`${this.apiBaseUrl}/meeting-notes/${this.currentNoteId}/share/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });

            if (response.status === 401) {
                this.showNotification('Session expired. Please log in again.', 'danger');
                return;
            }

            let data;
            try {
                data = await response.json();
            } catch (e) {
                // Ignore JSON parse error if body is empty
            }

            if (!response.ok) {
                throw new Error(data && data.error ? data.error : 'Failed to generate share link');
            }

            if (data.error) throw new Error(data.error);

            document.getElementById('share-link-input').value = data.share_url;
            document.getElementById('share-error-msg').style.display = 'none';

            // Show share modal using Bootstrap
            this.modals.shareNoteModal.show();
        } catch (error) {
            console.error('Error sharing note:', error);
            this.showNotification(error.message, 'danger');
        }
    }

    /**
     * Copy share link to clipboard
     */
    copyShareLink(btnElement) {
        const copyText = document.getElementById('share-link-input');
        copyText.select();
        document.execCommand("copy");

        const btn = btnElement.closest('button') || document.getElementById('copy-link-btn');
        const originalHtml = btn.innerHTML;
        btn.innerHTML = '<i class="bi bi-check"></i> Copied!';
        setTimeout(() => {
            btn.innerHTML = originalHtml;
        }, 2000);
    }

    /**
     * Toggle note status
     */
    async toggleNoteStatus(noteId) {
        try {
            const note = this.allNotes.find(n => n.id === noteId);
            if (!note) return;

            const newStatus = note.status === 'draft' ? 'completed' : 'draft';

            const response = await fetch(`${this.apiBaseUrl}/meeting-notes/${noteId}/`, {
                method: 'PATCH',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({ status: newStatus })
            });

            if (response.status === 401) {
                this.showNotification('Session expired. Please log in again.', 'danger');
                return;
            }

            if (!response.ok) throw new Error('Failed to update status');

            this.showNotification('Status updated successfully', 'success');
            this.loadMeetingNotes(this.currentFilters);
        } catch (error) {
            console.error('Error updating note status:', error);
            this.showNotification('Error updating status', 'danger');
        }
    }

    /**
     * Apply filters and reload notes
     */
    applyFilters() {
        this.loadMeetingNotes(this.currentFilters);
    }

    /**
     * Reset all filters
     */
    resetFilters() {
        this.currentFilters = {
            status: '',
            priority: '',
            tags: [],
            search: ''
        };

        document.getElementById('meeting-notes-search').value = '';
        document.getElementById('meeting-status-filter').value = '';
        document.getElementById('meeting-priority-filter').value = '';
        document.getElementById('meeting-tags-filter').value = '';

        this.loadMeetingNotes();
    }

    /**
     * Populate tag filter dropdown
     */
    populateTagFilters() {
        const select = document.getElementById('meeting-tags-filter');
        if (!select) return;

        select.innerHTML = this.allTags
            .map(tag => `<option value="${tag.id}">${tag.name}</option>`)
            .join('');
    }

    /**
     * Populate tag selectors in the form
     */
    populateTagSelectors() {
        const container = document.getElementById('meeting-tags-container');
        if (!container) return;

        container.innerHTML = this.allTags
            .map(tag => `
                <div class="meeting-tag-chip" data-tag-id="${tag.id}" style="background-color: ${tag.color}20; border-color: ${tag.color}; color: ${tag.color};">
                    <span style="font-weight: 500;">${this.escapeHtml(tag.name)}</span>
                    <i class="bi bi-check-circle-fill check-icon" style="display: none; color: white; margin-left: 5px;"></i>
                </div>
            `)
            .join('');

        // No need to attach listeners - global event delegation handles tag clicks
    }

    /**
     * HELPER METHODS
     */

    renderTagsBadges(tags, compact = false) {
        if (!tags || tags.length === 0) return '';
        return tags
            .map(tag => `<span class="badge" style="background-color: ${tag.color}">${this.escapeHtml(tag.name)}</span>`)
            .join(' ');
    }

    getStatusBadgeColor(status) {
        const colors = {
            'draft': 'warning',
            'completed': 'success',
            'archived': 'secondary'
        };
        return colors[status] || 'secondary';
    }

    getPriorityBadgeColor(priority) {
        const colors = {
            'low': 'info',
            'medium': 'warning',
            'high': 'danger',
            'critical': 'danger'
        };
        return colors[priority] || 'secondary';
    }

    getPriorityColor(priority) {
        const colors = {
            'low': 'info',
            'medium': 'primary',
            'high': 'warning',
            'critical': 'danger'
        };
        return colors[priority] || 'secondary';
    }

    formatDate(dateString) {
        if (!dateString) return '';
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
    }

    formatDateTime(dateTimeString) {
        if (!dateTimeString) return '';
        const date = new Date(dateTimeString);
        return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    }

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    showLoading(show) {
        const loader = document.getElementById('meeting-notes-loading');
        if (loader) {
            loader.style.display = show ? 'block' : 'none';
        }
    }

    showNotification(message, type = 'info') {
        // Create alert element
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(alertDiv);

        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }

    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value ||
            document.cookie.split('; ').find(row => row.startsWith('csrftoken='))?.split('=')[1] ||
            '';
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('meeting-notes-section')) {
        window.meetingNotesManager = new MeetingNotesManager();
    }
});

