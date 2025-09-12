/**
 * ===================================================================
 * 🎨 THEME MANAGEMENT PAGE - דף ניהול התבניות
 * ===================================================================
 * JavaScript ייעודי לדף ניהול התבניות עם חיבור מלא ל-API
 */

class ThemeManagementPage {
    constructor() {
        this.availableThemes = [];
        this.currentTheme = null;
        this.selectedFile = null;
        this.isUploading = false;
        this.previewTimeout = null;
        
        // API endpoints
        this.apiEndpoints = {
            available: '/api/themes/available',
            current: '/api/themes/current',
            apply: '/api/themes/apply',
            import: '/api/themes/import',
            create: '/api/themes/create'
        };
        
        this.init();
    }
    
    /**
     * אתחול הדף
     */
    async init() {
        console.log('🎨 Theme Management Page initializing...');
        
        // אתחול event listeners
        this.initEventListeners();
        
        // טעינת תבניות זמינות
        await this.loadAvailableThemes();
        
        // טעינת תבנית נוכחית
        await this.loadCurrentTheme();
        
        // אתחול התצוגה המקדימה
        this.initPreview();
        
        console.log('✅ Theme Management Page initialized successfully');
    }
    
    /**
     * אתחול event listeners
     */
    initEventListeners() {
        // Color picker changes
        const colorInputs = ['primary-color', 'secondary-color', 'background-color', 'text-color'];
        colorInputs.forEach(id => {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('input', () => this.updatePreview());
            }
        });
        
        // Range input changes
        const rangeInputs = ['border-radius', 'card-opacity'];
        rangeInputs.forEach(id => {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('input', () => this.updatePreview());
            }
        });
        
        // Tab changes
        const tabButtons = document.querySelectorAll('[data-bs-toggle="tab"]');
        tabButtons.forEach(button => {
            button.addEventListener('shown.bs.tab', (e) => {
                const targetTab = e.target.getAttribute('data-bs-target');
                if (targetTab === '#theme-selection') {
                    this.loadAvailableThemes();
                }
            });
        });
    }
    
    /**
     * טעינת התבניות הזמינות
     */
    async loadAvailableThemes() {
        try {
            const response = await fetch(this.apiEndpoints.available);
            const data = await response.json();
            
            if (data.success) {
                this.availableThemes = data.themes;
                this.renderThemeGrid();
            } else {
                this.showError('שגיאה בטעינת התבניות: ' + data.error);
            }
        } catch (error) {
            console.error('Error loading themes:', error);
            this.showError('שגיאה בתקשורת עם השרת');
        }
    }
    
    /**
     * טעינת התבנית הנוכחית
     */
    async loadCurrentTheme() {
        try {
            const response = await fetch(this.apiEndpoints.current);
            const data = await response.json();
            
            if (data.success) {
                this.currentTheme = data.currentTheme;
            }
        } catch (error) {
            console.error('Error loading current theme:', error);
        }
    }
    
    /**
     * רינדור רשת התבניות
     */
    renderThemeGrid() {
        const grid = document.getElementById('theme-grid');
        if (!grid) return;
        
        if (this.availableThemes.length === 0) {
            grid.innerHTML = `
                <div class="col-12 text-center py-5">
                    <i class="fas fa-exclamation-circle fa-3x text-muted mb-3"></i>
                    <h5 class="text-muted">לא נמצאו תבניות זמינות</h5>
                    <p class="text-muted">נסה ליצור תבנית חדשה או לייבא תבנית</p>
                </div>
            `;
            return;
        }
        
        const themesHtml = this.availableThemes.map(theme => {
            const isActive = theme.id === this.currentTheme;
            return `
                <div class="col-md-6 col-lg-4 col-xl-3 mb-4">
                    <div class="theme-card ${isActive ? 'theme-active' : ''}" data-theme-id="${theme.id}">
                        <div class="theme-preview">
                            <img src="${theme.previewImage || '/static/images/theme-placeholder.png'}" 
                                 alt="${theme.name}" class="theme-image">
                            ${isActive ? '<div class="theme-active-badge"><i class="fas fa-check"></i> פעיל</div>' : ''}
                        </div>
                        <div class="theme-info p-3">
                            <h6 class="theme-title mb-2">${theme.name}</h6>
                            <p class="theme-description small text-muted mb-3">${theme.description}</p>
                            <div class="theme-meta small mb-3">
                                <span class="badge bg-secondary me-2">${theme.category}</span>
                                <span class="text-muted">v${theme.version}</span>
                                ${theme.isDark ? '<span class="badge bg-dark ms-2">כהה</span>' : ''}
                            </div>
                            <div class="theme-actions d-flex gap-2">
                                <button class="btn btn-primary btn-sm flex-fill" 
                                        onclick="themeManagement.applyTheme('${theme.id}')"
                                        ${isActive ? 'disabled' : ''}>
                                    <i class="fas fa-${isActive ? 'check' : 'paint-brush'} me-1"></i>
                                    ${isActive ? 'פעיל' : 'החל'}
                                </button>
                                <button class="btn btn-outline-secondary btn-sm" 
                                        onclick="themeManagement.previewTheme('${theme.id}')">
                                    <i class="fas fa-eye"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
        
        grid.innerHTML = themesHtml;
    }
    
    /**
     * החלת תבנית
     */
    async applyTheme(themeId) {
        try {
            this.showLoading(`מחיל תבנית...`);
            
            const response = await fetch(this.apiEndpoints.apply, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ themeId: themeId })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.currentTheme = themeId;
                this.showSuccess(data.message);
                
                // עדכון הממשק
                this.renderThemeGrid();
                
                // החלת התבנית באמצעות ThemeManager
                if (window.themeManager) {
                    await window.themeManager.loadTheme(themeId);
                }
                
                // רענון הדף אחרי עיכוב קצר כדי שהמשתמש יראה את השינוי
                setTimeout(() => {
                    window.location.reload();
                }, 1500);
                
            } else {
                this.showError('שגיאה בהחלת התבנית: ' + data.error);
            }
        } catch (error) {
            console.error('Error applying theme:', error);
            this.showError('שגיאה בתקשורת עם השרת');
        } finally {
            this.hideLoading();
        }
    }
    
    /**
     * תצוגה מקדימה של תבנית
     */
    async previewTheme(themeId) {
        const theme = this.availableThemes.find(t => t.id === themeId);
        if (!theme) return;
        
        // הצגת modal עם תצוגה מקדימה
        this.showPreviewModal(theme);
    }
    
    /**
     * הצגת modal תצוגה מקדימה
     */
    showPreviewModal(theme) {
        const modalHtml = `
            <div class="modal fade" id="themePreviewModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">
                                <i class="fas fa-eye me-2"></i>
                                תצוגה מקדימה: ${theme.name}
                            </h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <div class="row">
                                <div class="col-md-8">
                                    <img src="${theme.previewImage || '/static/images/theme-placeholder.png'}" 
                                         alt="${theme.name}" class="img-fluid rounded">
                                </div>
                                <div class="col-md-4">
                                    <h6>פרטים</h6>
                                    <p><strong>תיאור:</strong> ${theme.description}</p>
                                    <p><strong>מחבר:</strong> ${theme.author}</p>
                                    <p><strong>גרסה:</strong> ${theme.version}</p>
                                    <p><strong>קטגוריה:</strong> ${theme.category}</p>
                                    <div class="features">
                                        <h6>תכונות:</h6>
                                        ${theme.features.map(feature => `<span class="badge bg-info me-1 mb-1">${feature}</span>`).join('')}
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">סגור</button>
                            <button type="button" class="btn btn-primary" onclick="themeManagement.applyTheme('${theme.id}')">
                                <i class="fas fa-paint-brush me-2"></i>
                                החל תבנית
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // הוספה לגוף הדף והצגה
        const existingModal = document.getElementById('themePreviewModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        const modal = new bootstrap.Modal(document.getElementById('themePreviewModal'));
        modal.show();
    }
    
    /**
     * יצירת תבנית מותאמת אישית
     */
    async generateCustomTheme() {
        try {
            const formData = this.getCustomThemeData();
            
            if (!formData.name.trim()) {
                this.showError('יש להזין שם לתבנית');
                return;
            }
            
            this.showLoading('יוצר תבנית מותאמת אישית...');
            
            const response = await fetch(this.apiEndpoints.create, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showSuccess('התבנית נוצרה בהצלחה!');
                
                // מעבר לטאב הראשון ורענון התבניות
                const firstTab = document.querySelector('[data-bs-target="#theme-selection"]');
                if (firstTab) {
                    firstTab.click();
                }
                
                setTimeout(() => {
                    this.loadAvailableThemes();
                }, 1000);
                
            } else {
                this.showError('שגיאה ביצירת התבנית: ' + data.error);
            }
            
        } catch (error) {
            console.error('Error creating custom theme:', error);
            this.showError('שגיאה בתקשורת עם השרת');
        } finally {
            this.hideLoading();
        }
    }
    
    /**
     * קבלת נתוני התבנית המותאמת אישית
     */
    getCustomThemeData() {
        return {
            name: document.getElementById('creator-theme-name')?.value || 'תבנית מותאמת',
            category: document.getElementById('creator-category')?.value || 'custom',
            primaryColor: document.getElementById('primary-color')?.value || '#007bff',
            secondaryColor: document.getElementById('secondary-color')?.value || '#6c757d',
            backgroundColor: document.getElementById('background-color')?.value || '#ffffff',
            textColor: document.getElementById('text-color')?.value || '#333333',
            borderRadius: document.getElementById('border-radius')?.value || '8',
            cardOpacity: document.getElementById('card-opacity')?.value || '95'
        };
    }
    
    /**
     * עדכון תצוגה מקדימה
     */
    updatePreview() {
        // Clear existing timeout
        if (this.previewTimeout) {
            clearTimeout(this.previewTimeout);
        }
        
        // Set new timeout to avoid too frequent updates
        this.previewTimeout = setTimeout(() => {
            const data = this.getCustomThemeData();
            const preview = document.getElementById('theme-preview');
            
            if (preview) {
                // עדכון CSS variables בתצוגה המקדימה
                preview.style.setProperty('--preview-primary', data.primaryColor);
                preview.style.setProperty('--preview-secondary', data.secondaryColor);
                preview.style.setProperty('--preview-bg', data.backgroundColor);
                preview.style.setProperty('--preview-text', data.textColor);
                preview.style.setProperty('--preview-radius', data.borderRadius + 'px');
                preview.style.setProperty('--preview-opacity', data.cardOpacity + '%');
                
                // עדכון אלמנטי התצוגה המקדימה
                const card = preview.querySelector('.preview-card');
                const button = preview.querySelector('.preview-btn');
                
                if (card) {
                    card.style.backgroundColor = data.backgroundColor;
                    card.style.color = data.textColor;
                    card.style.borderRadius = data.borderRadius + 'px';
                    card.style.opacity = data.cardOpacity / 100;
                    card.style.border = `1px solid ${data.primaryColor}`;
                }
                
                if (button) {
                    button.style.backgroundColor = data.primaryColor;
                    button.style.borderColor = data.primaryColor;
                    button.style.borderRadius = (data.borderRadius / 2) + 'px';
                }
            }
            
            // עדכון תצוגת הערכים
            this.updateRangeDisplays();
            
        }, 100);
    }
    
    /**
     * עדכון תצוגת ערכי הטווחים
     */
    updateRangeDisplays() {
        const borderRadius = document.getElementById('border-radius');
        const cardOpacity = document.getElementById('card-opacity');
        
        if (borderRadius) {
            const display = borderRadius.parentElement.querySelector('.range-value');
            if (display) {
                display.textContent = borderRadius.value + 'px';
            }
        }
        
        if (cardOpacity) {
            const display = cardOpacity.parentElement.querySelector('.range-value');
            if (display) {
                display.textContent = cardOpacity.value + '%';
            }
        }
    }
    
    /**
     * אתחול תצוגה מקדימה
     */
    initPreview() {
        const preview = document.getElementById('theme-preview');
        if (!preview) return;
        
        // הוספת CSS לתצוגה מקדימה
        const style = document.createElement('style');
        style.textContent = `
            .preview-container {
                background: var(--preview-bg, #f8f9fa);
                border-radius: var(--preview-radius, 8px);
                padding: 20px;
                min-height: 200px;
            }
            .preview-card {
                background: rgba(255, 255, 255, var(--preview-opacity, 0.95));
                border: 1px solid var(--preview-primary, #007bff);
                border-radius: var(--preview-radius, 8px);
                padding: 15px;
                color: var(--preview-text, #333);
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
            }
            .preview-header {
                font-weight: 600;
                margin-bottom: 10px;
                color: var(--preview-primary, #007bff);
            }
            .preview-btn {
                background: var(--preview-primary, #007bff);
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: calc(var(--preview-radius, 8px) / 2);
                cursor: pointer;
                font-size: 14px;
                transition: all 0.3s ease;
            }
            .preview-btn:hover {
                opacity: 0.8;
                transform: translateY(-1px);
            }
        `;
        document.head.appendChild(style);
        
        // עדכון ראשוני
        this.updatePreview();
    }
    
    // ==================== FILE UPLOAD FUNCTIONS ====================
    
    /**
     * טיפול בגרירת קבצים
     */
    dragOverHandler(event) {
        event.preventDefault();
        const dropZone = document.getElementById('file-drop-zone');
        if (dropZone) {
            dropZone.classList.add('drag-over');
        }
    }
    
    dragEnterHandler(event) {
        event.preventDefault();
    }
    
    dragLeaveHandler(event) {
        event.preventDefault();
        const dropZone = document.getElementById('file-drop-zone');
        if (dropZone && !dropZone.contains(event.relatedTarget)) {
            dropZone.classList.remove('drag-over');
        }
    }
    
    /**
     * טיפול בשחרור קבצים
     */
    dropHandler(event) {
        event.preventDefault();
        const dropZone = document.getElementById('file-drop-zone');
        if (dropZone) {
            dropZone.classList.remove('drag-over');
        }
        
        const files = event.dataTransfer.files;
        if (files.length > 0) {
            this.handleFileSelect({ target: { files: files } });
        }
    }
    
    /**
     * טיפול בבחירת קבצים
     */
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (!file) return;
        
        // בדיקת סוג קובץ
        const allowedTypes = ['text/css', 'application/json', 'application/zip'];
        const allowedExtensions = ['css', 'json', 'zip'];
        
        const fileExtension = file.name.split('.').pop().toLowerCase();
        
        if (!allowedExtensions.includes(fileExtension)) {
            this.showError('סוג קובץ לא נתמך. קבצים נתמכים: CSS, JSON, ZIP');
            return;
        }
        
        // בדיקת גודל קובץ (5MB max)
        if (file.size > 5 * 1024 * 1024) {
            this.showError('הקובץ גדול מדי. גודל מקסימלי: 5MB');
            return;
        }
        
        this.selectedFile = file;
        this.showFileInfo(file);
    }
    
    /**
     * הצגת מידע על הקובץ
     */
    showFileInfo(file) {
        const infoForm = document.getElementById('theme-info-form');
        if (!infoForm) return;
        
        // מילוי שם ברירת מחדל
        const nameInput = document.getElementById('theme-name');
        if (nameInput && !nameInput.value) {
            nameInput.value = file.name.replace(/\.[^/.]+$/, "");
        }
        
        infoForm.classList.remove('d-none');
    }
    
    /**
     * ביטול יבוא
     */
    cancelImport() {
        this.selectedFile = null;
        
        const infoForm = document.getElementById('theme-info-form');
        if (infoForm) {
            infoForm.classList.add('d-none');
        }
        
        const fileInput = document.getElementById('theme-file-input');
        if (fileInput) {
            fileInput.value = '';
        }
        
        // נקה טפסים
        ['theme-name', 'theme-author', 'theme-description'].forEach(id => {
            const element = document.getElementById(id);
            if (element) element.value = '';
        });
    }
    
    /**
     * אישור יבוא
     */
    async confirmImport() {
        if (!this.selectedFile) {
            this.showError('לא נבחר קובץ לייבוא');
            return;
        }
        
        const themeName = document.getElementById('theme-name')?.value;
        if (!themeName?.trim()) {
            this.showError('יש להזין שם לתבנית');
            return;
        }
        
        try {
            this.showImportProgress();
            
            const formData = new FormData();
            formData.append('theme_file', this.selectedFile);
            formData.append('theme_name', themeName);
            formData.append('theme_author', document.getElementById('theme-author')?.value || '');
            formData.append('theme_description', document.getElementById('theme-description')?.value || '');
            
            const response = await fetch(this.apiEndpoints.import, {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showSuccess('התבנית יובאה בהצלחה!');
                this.cancelImport();
                
                // מעבר לטאב הראשון ורענון התבניות
                const firstTab = document.querySelector('[data-bs-target="#theme-selection"]');
                if (firstTab) {
                    firstTab.click();
                }
                
                setTimeout(() => {
                    this.loadAvailableThemes();
                }, 1000);
                
            } else {
                this.showError('שגיאה בייבוא התבנית: ' + data.error);
            }
            
        } catch (error) {
            console.error('Error importing theme:', error);
            this.showError('שגיאה בתקשורת עם השרת');
        } finally {
            this.hideImportProgress();
        }
    }
    
    /**
     * הצגת התקדמות יבוא
     */
    showImportProgress() {
        const progress = document.getElementById('import-progress');
        const infoForm = document.getElementById('theme-info-form');
        
        if (progress) {
            progress.classList.remove('d-none');
            // אנימציה של progress bar
            const progressBar = progress.querySelector('.progress-bar');
            if (progressBar) {
                let width = 0;
                const interval = setInterval(() => {
                    width += Math.random() * 30;
                    if (width >= 90) {
                        clearInterval(interval);
                        width = 90;
                    }
                    progressBar.style.width = width + '%';
                }, 200);
            }
        }
        
        if (infoForm) {
            infoForm.style.opacity = '0.5';
            infoForm.style.pointerEvents = 'none';
        }
    }
    
    /**
     * הסתרת התקדמות יבוא
     */
    hideImportProgress() {
        const progress = document.getElementById('import-progress');
        const infoForm = document.getElementById('theme-info-form');
        
        if (progress) {
            // השלמת האנימציה
            const progressBar = progress.querySelector('.progress-bar');
            if (progressBar) {
                progressBar.style.width = '100%';
            }
            
            setTimeout(() => {
                progress.classList.add('d-none');
                if (progressBar) {
                    progressBar.style.width = '0%';
                }
            }, 500);
        }
        
        if (infoForm) {
            infoForm.style.opacity = '1';
            infoForm.style.pointerEvents = 'auto';
        }
    }
    
    // ==================== MODAL AND TAB FUNCTIONS ====================
    
    /**
     * פתיחת יוצר התבניות
     */
    showThemeCreator() {
        const modal = document.getElementById('themeCreatorModal');
        if (modal) {
            const bsModal = new bootstrap.Modal(modal);
            bsModal.show();
        }
    }
    
    /**
     * מעבר לטאב יוצר התבניות
     */
    switchToCreatorTab() {
        const creatorTab = document.querySelector('[data-bs-target="#theme-creator"]');
        if (creatorTab) {
            creatorTab.click();
        }
        
        // סגירת המודאל
        const modal = document.getElementById('themeCreatorModal');
        if (modal) {
            const bsModal = bootstrap.Modal.getInstance(modal);
            if (bsModal) bsModal.hide();
        }
    }
    
    /**
     * מעבר לטאב יבוא תבניות
     */
    switchToImportTab() {
        const importTab = document.querySelector('[data-bs-target="#theme-import"]');
        if (importTab) {
            importTab.click();
        }
        
        // סגירת המודאל
        const modal = document.getElementById('themeCreatorModal');
        if (modal) {
            const bsModal = bootstrap.Modal.getInstance(modal);
            if (bsModal) bsModal.hide();
        }
    }
    
    // ==================== UTILITY FUNCTIONS ====================
    
    /**
     * הצגת הודעת שגיאה
     */
    showError(message) {
        this.showNotification(message, 'error');
    }
    
    /**
     * הצגת הודעת הצלחה
     */
    showSuccess(message) {
        this.showNotification(message, 'success');
    }
    
    /**
     * הצגת הודעה
     */
    showNotification(message, type = 'info') {
        // יצירת toast notification
        const toastHtml = `
            <div class="toast align-items-center text-white bg-${type === 'error' ? 'danger' : type === 'success' ? 'success' : 'info'} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        <i class="fas fa-${type === 'error' ? 'exclamation-circle' : type === 'success' ? 'check-circle' : 'info-circle'} me-2"></i>
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;
        
        // הוספה לקונטיינר או יצירת אחד
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '9999';
            document.body.appendChild(container);
        }
        
        container.insertAdjacentHTML('beforeend', toastHtml);
        const toast = container.lastElementChild;
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // הסרה אחרי הצגה
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }
    
    /**
     * הצגת טעינה
     */
    showLoading(message = 'טוען...') {
        const loadingHtml = `
            <div class="modal fade" id="loadingModal" data-bs-backdrop="static" data-bs-keyboard="false">
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-body text-center py-4">
                            <div class="spinner-border text-primary mb-3" role="status">
                                <span class="visually-hidden">טוען...</span>
                            </div>
                            <h5 id="loading-message">${message}</h5>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        const existingModal = document.getElementById('loadingModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        document.body.insertAdjacentHTML('beforeend', loadingHtml);
        const modal = new bootstrap.Modal(document.getElementById('loadingModal'));
        modal.show();
    }
    
    /**
     * הסתרת טעינה
     */
    hideLoading() {
        const modal = document.getElementById('loadingModal');
        if (modal) {
            const bsModal = bootstrap.Modal.getInstance(modal);
            if (bsModal) {
                bsModal.hide();
                setTimeout(() => modal.remove(), 300);
            }
        }
    }
}

// ==================== GLOBAL FUNCTIONS FOR HTML EVENTS ====================

// אתחול המערכת כשהדף נטען
let themeManagement;

document.addEventListener('DOMContentLoaded', function() {
    themeManagement = new ThemeManagementPage();
});

// פונקציות גלובליות שנקראות מה-HTML
window.showThemeCreator = () => themeManagement?.showThemeCreator();
window.switchToCreatorTab = () => themeManagement?.switchToCreatorTab();
window.switchToImportTab = () => themeManagement?.switchToImportTab();
window.generateCustomTheme = () => themeManagement?.generateCustomTheme();
window.updatePreview = () => themeManagement?.updatePreview();
window.previewTheme = (themeId) => themeManagement?.previewTheme(themeId);

// File upload functions
window.dropHandler = (event) => themeManagement?.dropHandler(event);
window.dragOverHandler = (event) => themeManagement?.dragOverHandler(event);
window.dragEnterHandler = (event) => themeManagement?.dragEnterHandler(event);
window.dragLeaveHandler = (event) => themeManagement?.dragLeaveHandler(event);
window.handleFileSelect = (event) => themeManagement?.handleFileSelect(event);
window.cancelImport = () => themeManagement?.cancelImport();
window.confirmImport = () => themeManagement?.confirmImport();

console.log('🎨 Theme Management Page Script Loaded');