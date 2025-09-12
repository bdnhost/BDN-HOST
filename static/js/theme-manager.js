/**
 * ===================================================================
 * 🎨 THEME MANAGER - מנהל התבניות המתקדם
 * ===================================================================
 * מערכת מתקדמת לניהול תבניות עיצוב עם טעינה דינמית ואחסון העדפות
 */

class ThemeManager {
    constructor() {
        this.themes = new Map();
        this.currentTheme = null;
        this.defaultTheme = 'glass-morphism';
        this.storageKey = 'sms-dashboard-theme';
        this.loadingElement = null;
        this.observers = [];
        
        this.init();
    }
    
    /**
     * אתחול המערכת
     */
    async init() {
        console.log('🎨 Theme Manager initializing...');
        
        // יצירת אלמנט טעינה
        this.createLoadingIndicator();
        
        // רישום התבניות הזמינות
        this.registerDefaultThemes();
        
        // טעינת העדפת המשתמש
        const savedTheme = this.getSavedTheme();
        const themeToLoad = savedTheme || this.defaultTheme;
        
        // טעינה ראשונית
        await this.loadTheme(themeToLoad);
        
        console.log('✅ Theme Manager initialized successfully');
    }
    
    /**
     * רישום התבניות הברירת מחדל
     */
    registerDefaultThemes() {
        // תבנית Glass Morphism
        this.registerTheme({
            id: 'glass-morphism',
            name: 'Glass Morphism',
            nameHe: 'זכוכית מודרנית',
            description: 'עיצוב מודרני עם אפקטי זכוכית',
            author: 'SMS Dashboard Team',
            version: '1.0.0',
            cssFiles: [
                '/static/css/themes/glass-morphism.css'
            ],
            previewImage: '/static/images/themes/glass-preview.jpg',
            category: 'modern',
            features: ['glass-effects', 'animations', 'responsive'],
            isDark: false
        });
        
        // תבנית Dark Mode
        this.registerTheme({
            id: 'dark-professional',
            name: 'Dark Professional',
            nameHe: 'מקצועי כהה',
            description: 'עיצוב כהה אלגנטי למשתמשים מתקדמים',
            author: 'SMS Dashboard Team',
            version: '1.0.0',
            cssFiles: [
                '/static/css/themes/dark-professional.css'
            ],
            previewImage: '/static/images/themes/dark-preview.jpg',
            category: 'professional',
            features: ['dark-mode', 'high-contrast', 'minimal'],
            isDark: true
        });
        
        // תבנית Minimal Clean
        this.registerTheme({
            id: 'minimal-clean',
            name: 'Minimal Clean',
            nameHe: 'נקי ומינימלי',
            description: 'עיצוב נקי ומינימלי ללא הסחות דעת',
            author: 'SMS Dashboard Team',
            version: '1.0.0',
            cssFiles: [
                '/static/css/themes/minimal-clean.css'
            ],
            previewImage: '/static/images/themes/minimal-preview.jpg',
            category: 'minimal',
            features: ['minimal', 'clean', 'fast-loading'],
            isDark: false
        });
        
        // תבנית Colorful Creative
        this.registerTheme({
            id: 'colorful-creative',
            name: 'Colorful Creative',
            nameHe: 'יצירתי צבעוני',
            description: 'עיצוב צבעוני ויצירתי עם גרדיינטים',
            author: 'SMS Dashboard Team',
            version: '1.0.0',
            cssFiles: [
                '/static/css/themes/colorful-creative.css'
            ],
            previewImage: '/static/images/themes/colorful-preview.jpg',
            category: 'creative',
            features: ['colorful', 'gradients', 'playful'],
            isDark: false
        });
    }
    
    /**
     * רישום תבנית חדשה
     */
    registerTheme(themeConfig) {
        if (!themeConfig.id) {
            throw new Error('Theme must have an ID');
        }
        
        // ולידציה של התבנית
        const requiredFields = ['name', 'cssFiles'];
        for (const field of requiredFields) {
            if (!themeConfig[field]) {
                throw new Error(`Theme missing required field: ${field}`);
            }
        }
        
        // הוספת ברירות מחדל
        const theme = {
            description: '',
            author: 'Unknown',
            version: '1.0.0',
            category: 'custom',
            features: [],
            isDark: false,
            previewImage: '/static/images/themes/default-preview.jpg',
            ...themeConfig
        };
        
        this.themes.set(theme.id, theme);
        console.log(`📝 Registered theme: ${theme.name} (${theme.id})`);
        
        // עדכון צופים
        this.notifyObservers('themeRegistered', theme);
    }
    
    /**
     * קבלת רשימת התבניות
     */
    getThemes() {
        return Array.from(this.themes.values());
    }
    
    /**
     * קבלת תבנית לפי ID
     */
    getTheme(id) {
        return this.themes.get(id);
    }
    
    /**
     * טעינת תבנית
     */
    async loadTheme(themeId, showLoading = true) {
        console.log(`🎨 Loading theme: ${themeId}`);
        
        const theme = this.getTheme(themeId);
        if (!theme) {
            console.error(`❌ Theme not found: ${themeId}`);
            return false;
        }
        
        try {
            if (showLoading) {
                this.showLoading();
            }
            
            // ניקוי תבניות קודמות
            await this.unloadCurrentTheme();
            
            // טעינת קבצי CSS של התבנית
            const loadPromises = theme.cssFiles.map(cssFile => this.loadCSS(cssFile));
            await Promise.all(loadPromises);
            
            // עדכון התבנית הנוכחית
            this.currentTheme = themeId;
            
            // שמירת העדפה
            this.saveTheme(themeId);
            
            // עדכון מחלקת הגוף
            this.updateBodyClass(themeId, theme);
            
            // עדכון משתנים דינמיים
            this.updateThemeVariables(theme);
            
            // הפעלת אירועים מותאמים אישית
            this.dispatchThemeEvent('themeLoaded', theme);
            
            if (showLoading) {
                // המתנה קצרה לאנימציה
                setTimeout(() => this.hideLoading(), 300);
            }
            
            console.log(`✅ Theme loaded successfully: ${theme.name}`);
            
            // עדכון צופים
            this.notifyObservers('themeChanged', theme);
            
            return true;
            
        } catch (error) {
            console.error(`❌ Failed to load theme ${themeId}:`, error);
            this.hideLoading();
            
            // טעינת תבנית ברירת מחדל בכישלון
            if (themeId !== this.defaultTheme) {
                console.log('🔄 Loading default theme as fallback');
                return await this.loadTheme(this.defaultTheme, false);
            }
            
            return false;
        }
    }
    
    /**
     * ביטול טעינת תבנית נוכחית
     */
    async unloadCurrentTheme() {
        if (!this.currentTheme) return;
        
        const currentTheme = this.getTheme(this.currentTheme);
        if (!currentTheme) return;
        
        // הסרת קבצי CSS של התבנית הנוכחית
        currentTheme.cssFiles.forEach(cssFile => {
            const linkId = this.getCSSLinkId(cssFile);
            const existingLink = document.getElementById(linkId);
            if (existingLink) {
                existingLink.remove();
            }
        });
        
        // ניקוי מחלקות הגוף
        document.body.className = document.body.className
            .replace(/theme-\w+/g, '')
            .replace(/\s+/g, ' ')
            .trim();
    }
    
    /**
     * טעינת קובץ CSS
     */
    loadCSS(cssFile) {
        return new Promise((resolve, reject) => {
            const linkId = this.getCSSLinkId(cssFile);
            
            // בדיקה אם הקובץ כבר נטען
            const existingLink = document.getElementById(linkId);
            if (existingLink) {
                resolve();
                return;
            }
            
            const link = document.createElement('link');
            link.id = linkId;
            link.rel = 'stylesheet';
            link.type = 'text/css';
            link.href = cssFile;
            
            link.onload = () => {
                console.log(`✅ CSS loaded: ${cssFile}`);
                resolve();
            };
            
            link.onerror = () => {
                console.error(`❌ Failed to load CSS: ${cssFile}`);
                reject(new Error(`Failed to load CSS: ${cssFile}`));
            };
            
            // הוספה לראש הדף
            document.head.appendChild(link);
        });
    }
    
    /**
     * קבלת ID עבור קובץ CSS
     */
    getCSSLinkId(cssFile) {
        return `theme-css-${cssFile.replace(/[\/\.]/g, '-')}`;
    }
    
    /**
     * עדכון מחלקת הגוף
     */
    updateBodyClass(themeId, theme) {
        document.body.classList.add(`theme-${themeId}`);
        
        if (theme.isDark) {
            document.body.classList.add('theme-dark');
        } else {
            document.body.classList.add('theme-light');
        }
        
        // הוספת תכונות
        theme.features.forEach(feature => {
            document.body.classList.add(`theme-feature-${feature}`);
        });
    }
    
    /**
     * עדכון משתנים דינמיים
     */
    updateThemeVariables(theme) {
        const root = document.documentElement;
        
        // עדכון משתנה התבנית הנוכחית
        root.style.setProperty('--current-theme', theme.id);
        root.style.setProperty('--theme-name', `"${theme.name}"`);
        
        // עדכון משתנים ספציפיים לתבנית (אם קיימים)
        if (theme.variables) {
            Object.entries(theme.variables).forEach(([key, value]) => {
                root.style.setProperty(`--${key}`, value);
            });
        }
    }
    
    /**
     * שמירת העדפת תבנית
     */
    saveTheme(themeId) {
        try {
            localStorage.setItem(this.storageKey, themeId);
        } catch (error) {
            console.warn('Could not save theme preference:', error);
        }
    }
    
    /**
     * קבלת העדפת תבנית שמורה
     */
    getSavedTheme() {
        try {
            return localStorage.getItem(this.storageKey);
        } catch (error) {
            console.warn('Could not load theme preference:', error);
            return null;
        }
    }
    
    /**
     * יצירת אינדיקטור טעינה
     */
    createLoadingIndicator() {
        this.loadingElement = document.createElement('div');
        this.loadingElement.className = 'theme-loading';
        this.loadingElement.innerHTML = `
            <div class="theme-loading-content">
                <div class="theme-spinner"></div>
                <p>טוען תבנית...</p>
            </div>
        `;
        document.body.appendChild(this.loadingElement);
    }
    
    /**
     * הצגת אינדיקטור טעינה
     */
    showLoading() {
        if (this.loadingElement) {
            this.loadingElement.classList.add('active');
        }
    }
    
    /**
     * הסתרת אינדיקטור טעינה
     */
    hideLoading() {
        if (this.loadingElement) {
            this.loadingElement.classList.remove('active');
        }
    }
    
    /**
     * הפעלת אירוע התבנית
     */
    dispatchThemeEvent(eventName, theme) {
        const event = new CustomEvent(eventName, {
            detail: {
                theme,
                themeId: theme.id,
                themeName: theme.name
            }
        });
        document.dispatchEvent(event);
    }
    
    /**
     * הוספת צופה לשינויי תבנית
     */
    addObserver(callback) {
        this.observers.push(callback);
    }
    
    /**
     * הסרת צופה
     */
    removeObserver(callback) {
        this.observers = this.observers.filter(obs => obs !== callback);
    }
    
    /**
     * עדכון צופים
     */
    notifyObservers(eventType, data) {
        this.observers.forEach(callback => {
            try {
                callback(eventType, data);
            } catch (error) {
                console.error('Observer error:', error);
            }
        });
    }
    
    /**
     * קבלת התבנית הנוכחית
     */
    getCurrentTheme() {
        return this.currentTheme ? this.getTheme(this.currentTheme) : null;
    }
    
    /**
     * בדיקה אם תבנית טעונה
     */
    isThemeLoaded(themeId) {
        return this.currentTheme === themeId;
    }
    
    /**
     * יצירת בורר תבניות UI
     */
    createThemeSelector(containerId) {
        const container = document.getElementById(containerId);
        if (!container) {
            console.error(`Container not found: ${containerId}`);
            return;
        }
        
        const themes = this.getThemes();
        const currentTheme = this.getCurrentTheme();
        
        // יצירת תצוגות מקדימות עם CSS במקום תמונות
        const getPreviewStyle = (themeId) => {
            const previewStyles = {
                'glass-morphism': 'background: linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%), linear-gradient(135deg, #667eea 0%, #764ba2 100%); backdrop-filter: blur(10px);',
                'dark-professional': 'background: linear-gradient(135deg, #1a1a1a 0%, #2d3748 100%);',
                'minimal-clean': 'background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%); border: 1px solid #e2e8f0;',
                'colorful-creative': 'background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 25%, #fecfef 75%, #ffc3a0 100%);'
            };
            return previewStyles[themeId] || 'background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);';
        };
        
        const selectorHTML = `
            <div class="theme-selector">
                <h3>בחר תבנית עיצוב</h3>
                <div class="theme-grid">
                    ${themes.map(theme => `
                        <div class="theme-option ${currentTheme?.id === theme.id ? 'active' : ''}" 
                             data-theme-id="${theme.id}">
                            <div class="theme-preview" style="${getPreviewStyle(theme.id)}">
                                <div class="theme-overlay">
                                    <button class="theme-select-btn" onclick="event.stopPropagation()">
                                        <i data-feather="check"></i> בחר תבנית
                                    </button>
                                </div>
                            </div>
                            <div class="theme-info">
                                <h4>${theme.nameHe || theme.name}</h4>
                                <p>${theme.description}</p>
                                <div class="theme-features">
                                    ${theme.features.map(feature => `<span class="feature-tag">${feature}</span>`).join('')}
                                </div>
                                <div class="theme-status">
                                    ${currentTheme?.id === theme.id ? '<span class="current-theme"><i data-feather="check-circle"></i> פעילה כעת</span>' : ''}
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
        
        container.innerHTML = selectorHTML;
        
        // הוספת מאזיני אירועים
        container.querySelectorAll('.theme-option').forEach(option => {
            option.addEventListener('click', async (e) => {
                const themeId = option.dataset.themeId;
                
                // הצגת אינדיקטור טעינה
                option.classList.add('loading');
                
                try {
                    // טעינת התבנית ושמירתה
                    await this.loadTheme(themeId);
                    
                    // עדכון המחלקה הפעילה
                    container.querySelectorAll('.theme-option').forEach(opt => {
                        opt.classList.remove('active');
                        opt.querySelector('.theme-status').innerHTML = '';
                    });
                    option.classList.add('active');
                    
                    // עדכון סטטוס
                    const statusElement = option.querySelector('.theme-status');
                    statusElement.innerHTML = '<span class="current-theme"><i data-feather="check-circle"></i> פעילה כעת</span>';
                    
                    // עדכון אייקונים
                    if (window.feather) {
                        feather.replace();
                    }
                    
                    console.log(`✅ Theme switched to: ${themeId}`);
                } catch (error) {
                    console.error('Failed to switch theme:', error);
                } finally {
                    option.classList.remove('loading');
                }
            });
        });
        
        // עדכון אייקונים אחרי יצירת הממשק
        setTimeout(() => {
            if (window.feather) {
                feather.replace();
            }
        }, 100);
    }
    
    /**
     * ייצוא הגדרות תבנית
     */
    exportThemeConfig(themeId) {
        const theme = this.getTheme(themeId);
        if (!theme) return null;
        
        return JSON.stringify(theme, null, 2);
    }
    
    /**
     * יבוא תבנית מקובץ JSON
     */
    async importTheme(configJson) {
        try {
            const themeConfig = JSON.parse(configJson);
            this.registerTheme(themeConfig);
            return true;
        } catch (error) {
            console.error('Failed to import theme:', error);
            return false;
        }
    }
    
    /**
     * מאפס את המערכת לברירת מחדל
     */
    async reset() {
        await this.loadTheme(this.defaultTheme);
        localStorage.removeItem(this.storageKey);
    }
}

// יצירת מופע גלובלי
window.ThemeManager = window.ThemeManager || new ThemeManager();

// ייצוא למודולים
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ThemeManager;
}

console.log('🎨 Theme Manager loaded successfully');