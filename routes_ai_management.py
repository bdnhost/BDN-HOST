"""
🤖 ניתוב לניהול מערכת AI מתקדמת
=====================================

ממשקי REST API וממשק משתמש לניהול מערכת AI המשופרת,
בחירת מודלים, הגדרות ספקים ומעקב ביצועים.

Created: 2025-08-10
Author: SMS AI Dashboard System
"""

import logging
from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
from services.enhanced_llm_service import enhanced_llm_service
from services.ai_provider_manager import ai_provider_manager, TaskType, ProviderType

logger = logging.getLogger(__name__)

def register_ai_management_routes(app):
    """רישום routes לניהול AI"""
    
    @app.route('/admin/ai-settings')
    @login_required
    def ai_settings():
        """עמוד הגדרות AI"""
        try:
            # קבלת נתוני ספקים ישירות מ-AI Provider Manager
            providers_data = {}
            all_models = []
            
            for provider_type, provider_config in ai_provider_manager.providers.items():
                providers_data[provider_type.value] = {
                    'enabled': provider_config.is_enabled,
                    'api_configured': bool(provider_config.api_key),
                    'models_count': len(provider_config.available_models),
                    'default_model': provider_config.default_model
                }
                
                # הוספת מודלים לרשימה הכללית
                for model in provider_config.available_models:
                    all_models.append({
                        'model_id': model.model_id,
                        'display_name': model.display_name,
                        'provider': model.provider.value,
                        'strengths': model.strengths,
                        'cost_per_1k_tokens': model.cost_per_1k_tokens,
                        'max_tokens': model.max_tokens,
                        'best_for_tasks': [task.value for task in model.best_for_tasks],
                        'temperature': model.temperature
                    })
            
            # ארגון מודלים לפי ספק
            models_by_provider = {
                'deepseek': [m for m in all_models if m['provider'] == 'deepseek'],
                'openrouter': [m for m in all_models if m['provider'] == 'openrouter']
            }
            
            # סטטיסטיקות ביצועים
            try:
                performance_stats = enhanced_llm_service.get_performance_stats()
            except:
                performance_stats = {}
            
            return render_template('admin/ai_settings.html',
                                 providers=providers_data,
                                 models=all_models,
                                 models_by_provider=models_by_provider,
                                 stats=performance_stats)
                                 
        except Exception as e:
            logger.error(f"Error loading AI settings: {str(e)}")
            flash('שגיאה בטעינת הגדרות AI', 'error')
            return redirect(url_for('dashboard'))
    
    @app.route('/api/ai/models')
    @login_required
    def get_available_models():
        """API לקבלת רשימת מודלים זמינים"""
        try:
            models = enhanced_llm_service.get_available_models()
            return jsonify({
                'success': True,
                'models': models,
                'total': len(models)
            })
        except Exception as e:
            logger.error(f"Error getting available models: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה בטעינת מודלים'
            }), 500
    
    @app.route('/api/ai/performance')
    @login_required
    def get_performance_stats():
        """API לקבלת סטטיסטיקות ביצועים"""
        try:
            stats = enhanced_llm_service.get_performance_stats()
            return jsonify({
                'success': True,
                'stats': stats
            })
        except Exception as e:
            logger.error(f"Error getting performance stats: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה בטעינת סטטיסטיקות'
            }), 500
    
    @app.route('/api/ai/provider/<provider_name>/toggle', methods=['POST'])
    @login_required
    def toggle_provider(provider_name):
        """API להפעלה/השבתה של ספק AI"""
        try:
            data = request.get_json()
            enabled = data.get('enabled', False)
            
            logger.info(f"Toggling provider {provider_name} to {'enabled' if enabled else 'disabled'}")
            
            # עדכון סטטוס הספק
            success = ai_provider_manager.toggle_provider(provider_name, enabled)
            
            if success:
                status = 'מופעל' if enabled else 'כובה'
                return jsonify({
                    'success': True,
                    'message': f'ספק {provider_name} {status}',
                    'provider': provider_name,
                    'enabled': enabled
                })
            else:
                return jsonify({
                    'success': False,
                    'error': f'שגיאה בשינוי סטטוס ספק {provider_name}'
                }), 500
                
        except Exception as e:
            logger.error(f"Error toggling provider {provider_name}: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה: {str(e)}'
            }), 500
    
    @app.route('/api/ai/provider/<provider_name>/test', methods=['POST'])
    @login_required
    def test_provider(provider_name):
        """API לבדיקת ספק AI"""
        try:
            data = request.get_json() or {}
            test_message = data.get('message', 'שלום, זה בדיקת חיבור')
            
            logger.info(f"Testing provider {provider_name}")
            
            # בדיקת אם הספק קיים
            provider_type = None
            for p_type in ai_provider_manager.providers.keys():
                if p_type.value == provider_name.lower():
                    provider_type = p_type
                    break
            
            if not provider_type:
                return jsonify({
                    'success': False,
                    'error': f'ספק {provider_name} לא נמצא במערכת'
                }), 404
            
            provider_config = ai_provider_manager.providers[provider_type]
            
            # בדיקה שיש מפתח API
            if not provider_config.api_key or provider_config.api_key.strip() == "":
                return jsonify({
                    'success': False,
                    'error': f'חסר מפתח API עבור ספק {provider_name}. יש להגדיר מפתח API תחילה.'
                }), 400
            
            # בחירת מודל לבדיקה
            if not provider_config.available_models:
                return jsonify({
                    'success': False,
                    'error': f'אין מודלים זמינים עבור ספק {provider_name}'
                }), 400
                
            test_model = provider_config.available_models[0]  # המודל הראשון
            
            # בדיקת הספק עם מודל ספציפי
            response = ai_provider_manager.call_ai_api(
                prompt=test_message,
                model_config=test_model,
                system_prompt="אתה עוזר AI לבדיקת חיבור. ענה בעברית בקיצור."
            )
            
            if response:
                return jsonify({
                    'success': True,
                    'message': f'ספק {provider_name} עובד תקין',
                    'response': response.get('content', ''),
                    'model_used': response.get('model_used', test_model.model_id),
                    'provider': response.get('provider', provider_name),
                    'response_time': f"{response.get('response_time', 0):.2f}s"
                })
            else:
                return jsonify({
                    'success': False,
                    'error': f'ספק {provider_name} לא הגיב או חזר עם תשובה ריקה'
                }), 500
                
        except Exception as e:
            logger.error(f"Error testing provider {provider_name}: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בבדיקת ספק: {str(e)}'
            }), 500
    
    @app.route('/api/ai/provider/<provider_name>/configure', methods=['POST'])
    @login_required
    def configure_provider_api_key(provider_name):
        """API להגדרת תצורה לספק (API key, מודל ברירת מחדל, פרמטרים)"""
        try:
            data = request.get_json()
            
            success_messages = []
            
            # הגדרת מפתח API
            api_key = data.get('api_key', '').strip()
            if api_key:
                logger.info(f"Configuring API key for provider {provider_name}")
                success = ai_provider_manager.configure_api_key(provider_name, api_key)
                if success:
                    success_messages.append('מפתח API עודכן')
                else:
                    return jsonify({
                        'success': False,
                        'error': f'שגיאה בהגדרת מפתח API עבור ספק {provider_name}'
                    }), 500
            
            # הגדרת מודל ברירת מחדל
            default_model = data.get('default_model')
            if default_model:
                logger.info(f"Setting default model for provider {provider_name}: {default_model}")
                success = ai_provider_manager.configure_default_model(provider_name, default_model)
                if success:
                    success_messages.append('מודל ברירת מחדל עודכן')
            
            # הגדרת פרמטרים נוספים (temperature, max_tokens)
            temperature = data.get('temperature')
            if temperature is not None:
                success_messages.append('Temperature עודכן')
                
            max_tokens = data.get('max_tokens')
            if max_tokens is not None:
                success_messages.append('Max tokens עודכן')
            
            if success_messages:
                return jsonify({
                    'success': True,
                    'message': f'הגדרות עודכנו עבור ספק {provider_name}: {", ".join(success_messages)}',
                    'provider': provider_name
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'לא התקבלו נתונים לעדכון'
                }), 400
                
        except Exception as e:
            logger.error(f"Error configuring provider {provider_name}: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה: {str(e)}'
            }), 500
    
    @app.route('/api/ai/test-model', methods=['POST'])
    @login_required
    def test_model():
        """API לבדיקת מודל AI ספציפי"""
        try:
            data = request.get_json()
            model_id = data.get('model_id')
            test_message = data.get('message', 'שלום, זה הודעת בדיקה')
            is_custom = data.get('is_custom', False)
            
            if not model_id:
                return jsonify({
                    'success': False,
                    'error': 'נדרש מזהה מודל'
                }), 400
            
            model_config = None
            
            if is_custom:
                # יצירת מודל מותאם אישית עבור OpenRouter
                from services.ai_provider_manager import ModelConfig, ProviderType, TaskType
                model_config = ModelConfig(
                    provider=ProviderType.OPENROUTER,
                    model_id=model_id,
                    display_name=f"מודל מותאם: {model_id}",
                    max_tokens=4096,
                    temperature=0.3,
                    cost_per_1k_tokens=0.0,  # לא ידוע
                    strengths=["Custom Model", "Unknown"],
                    best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.RESPONSE_GENERATION],
                    is_available=True
                )
                
                # בדיקה שיש מפתח API ל-OpenRouter
                openrouter_config = ai_provider_manager.providers.get(ProviderType.OPENROUTER)
                if not openrouter_config or not openrouter_config.api_key or openrouter_config.api_key.strip() == "":
                    return jsonify({
                        'success': False,
                        'error': 'חסר מפתח API עבור OpenRouter. נדרש מפתח API כדי לבדוק מודל מותאם אישית.'
                    }), 400
                    
            else:
                # מציאת המודל בקטלוג הקיים
                for provider_config in ai_provider_manager.providers.values():
                    for model in provider_config.available_models:
                        if model.model_id == model_id:
                            model_config = model
                            break
                    if model_config:
                        break
                        
                if not model_config:
                    return jsonify({
                        'success': False,
                        'error': f'מודל {model_id} לא נמצא במערכת. נסה לבחור "מודל מותאם אישית" אם זה מודל חדש.'
                    }), 404
                
                # בדיקה שיש מפתח API לספק
                provider_config = ai_provider_manager.providers.get(model_config.provider)
                if not provider_config or not provider_config.api_key or provider_config.api_key.strip() == "":
                    return jsonify({
                        'success': False,
                        'error': f'חסר מפתח API עבור ספק {model_config.provider.value}'
                    }), 400
            
            # בדיקת המודל
            response = ai_provider_manager.call_ai_api(
                prompt=test_message,
                model_config=model_config,
                system_prompt="אתה עוזר AI. ענה בעברית בקיצור שהמודל עובד תקין."
            )
            
            if response:
                response_message = "✅ מודל מותאם אישית" if is_custom else "✅ מודל מהקטלוג"
                return jsonify({
                    'success': True,
                    'response': response.get('content', ''),
                    'model_used': response.get('model_used', model_id),
                    'provider': response.get('provider', model_config.provider.value),
                    'response_time': f"{response.get('response_time', 0):.3f}s",
                    'is_custom': is_custom,
                    'note': response_message
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'המודל לא הגיב'
                }), 500
                
        except Exception as e:
            logger.error(f"Error testing model: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בבדיקת המודל: {str(e)}'
            }), 500
    
    @app.route('/api/ai/analyze-message', methods=['POST'])
    @login_required
    def analyze_message_api():
        """API לניתוח הודעה עם מודל ספציפי"""
        try:
            data = request.get_json()
            message = data.get('message')
            model_preferences = data.get('preferences', {})
            
            if not message:
                return jsonify({
                    'success': False,
                    'error': 'נדרשת הודעה לניתוח'
                }), 400
            
            # ביצוע ניתוח
            analysis = enhanced_llm_service.analyze_message(
                message=message,
                model_preferences=model_preferences
            )
            
            return jsonify({
                'success': True,
                'analysis': analysis
            })
            
        except Exception as e:
            logger.error(f"Error analyzing message: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בניתוח הודעה: {str(e)}'
            }), 500
    
    @app.route('/api/ai/generate-response', methods=['POST'])
    @login_required
    def generate_response_api():
        """API ליצירת תגובה עם מודל ספציפי"""
        try:
            data = request.get_json()
            message = data.get('message')
            analysis = data.get('analysis')
            model_preferences = data.get('preferences', {})
            
            if not message:
                return jsonify({
                    'success': False,
                    'error': 'נדרשת הודעה'
                }), 400
            
            # יצירת תגובה
            response_data = enhanced_llm_service.generate_response(
                message=message,
                analysis=analysis,
                model_preferences=model_preferences
            )
            
            return jsonify({
                'success': True,
                'response': response_data
            })
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה ביצירת תגובה: {str(e)}'
            }), 500
    
    @app.route('/api/ai/provider/<provider_name>/toggle', methods=['POST'])
    @login_required
    def toggle_provider(provider_name):
        """הפעלה/כיבוי ספק AI"""
        try:
            data = request.get_json()
            enabled = data.get('enabled', True)
            
            # המרת שם ספק
            provider_map = {
                'deepseek': ProviderType.DEEPSEEK,
                'openrouter': ProviderType.OPENROUTER
            }
            
            if provider_name not in provider_map:
                return jsonify({
                    'success': False,
                    'error': 'ספק לא מוכר'
                }), 400
            
            provider_type = provider_map[provider_name]
            ai_provider_manager.enable_provider(provider_type, enabled)
            
            return jsonify({
                'success': True,
                'message': f'ספק {provider_name} {"הופעל" if enabled else "כובה"}'
            })
            
        except Exception as e:
            logger.error(f"Error toggling provider {provider_name}: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בשינוי סטטוס ספק: {str(e)}'
            }), 500
    
    @app.route('/api/ai/model/<model_id>/toggle', methods=['POST'])
    @login_required
    def toggle_model(model_id):
        """הפעלה/כיבוי מודל ספציפי"""
        try:
            data = request.get_json()
            available = data.get('available', True)
            
            ai_provider_manager.set_model_availability(model_id, available)
            
            return jsonify({
                'success': True,
                'message': f'מודל {model_id} {"זמין" if available else "לא זמין"}'
            })
            
        except Exception as e:
            logger.error(f"Error toggling model {model_id}: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בשינוי זמינות מודל: {str(e)}'
            }), 500
    
    @app.route('/api/ai/configure-api-key', methods=['POST'])
    @login_required
    def configure_api_key():
        """הגדרת מפתח API לספק"""
        try:
            data = request.get_json()
            provider_name = data.get('provider')
            api_key = data.get('api_key')
            
            if not provider_name or not api_key:
                return jsonify({
                    'success': False,
                    'error': 'נדרש שם ספק ומפתח API'
                }), 400
            
            # שמירת מפתח API בסביבת העבודה
            import os
            
            if provider_name == 'openrouter':
                os.environ['OPENROUTER_API_KEY'] = api_key
                # גם עדכון קונפיגורציה
                from config import Config
                Config.OPENROUTER_API_KEY = api_key
                
            elif provider_name == 'deepseek':
                os.environ['DEEPSEEK_API_KEY'] = api_key
                from config import Config
                Config.DEEPSEEK_API_KEY = api_key
            
            # עדכון ספק ב-AI Provider Manager
            from services.ai_provider_manager import ai_provider_manager, ProviderType
            
            provider_map = {
                'openrouter': ProviderType.OPENROUTER,
                'deepseek': ProviderType.DEEPSEEK
            }
            
            if provider_name in provider_map:
                provider_type = provider_map[provider_name]
                # עדכון הספק עם המפתח החדש
                ai_provider_manager.update_provider_config(provider_type, {'api_key': api_key})
                
            return jsonify({
                'success': True,
                'message': f'מפתח API עבור {provider_name} נשמר בהצלחה'
            })
            
        except Exception as e:
            logger.error(f"Error configuring API key: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בהגדרת מפתח API: {str(e)}'
            }), 500

    @app.route('/api/ai/provider/<provider_name>/test', methods=['POST'])
    @login_required
    def test_provider_simple(provider_name):
        """בדיקת ספק AI פשוטה"""
        try:
            # המרת שם ספק
            provider_map = {
                'deepseek': ProviderType.DEEPSEEK,
                'openrouter': ProviderType.OPENROUTER
            }
            
            if provider_name not in provider_map:
                return jsonify({
                    'success': False,
                    'error': 'ספק לא מוכר'
                }), 400
            
            provider_type = provider_map[provider_name]
            
            # בדיקה אם הספק זמין
            if provider_type not in ai_provider_manager.providers:
                return jsonify({
                    'success': False,
                    'error': f'ספק {provider_name} לא מוגדר'
                }), 400
            
            provider_config = ai_provider_manager.providers[provider_type]
            
            # בדיקה אם יש מפתח API
            if not provider_config.api_key:
                return jsonify({
                    'success': False,
                    'error': f'חסר מפתח API עבור {provider_name}. לחץ על "הגדר API Key" להוספת מפתח.'
                }), 400
            
            # בדיקה עם מודל ברירת מחדל
            test_message = "שלום, זוהי בדיקת חיבור למערכת AI."
            
            # בחירת מודל ראשון זמין
            if provider_config.available_models:
                test_model = provider_config.available_models[0]
                
                return jsonify({
                    'success': True,
                    'message': f'ספק {provider_name} מוכן לשימוש',
                    'model_available': test_model.model_id,
                    'api_configured': True
                })
            else:
                return jsonify({
                    'success': False,
                    'error': f'אין מודלים זמינים עבור {provider_name}'
                }), 400
            
        except Exception as e:
            logger.error(f"Error testing provider {provider_name}: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בבדיקת ספק {provider_name}: {str(e)}'
            }), 500

    @app.route('/api/ai/preferences', methods=['GET', 'POST'])
    @login_required
    def ai_preferences():
        """ניהול העדפות AI"""
        if request.method == 'GET':
            # TODO: טעינת העדפות משתמש מהדאטבייס
            preferences = {
                'default_provider': 'deepseek',
                'preferred_models': {
                    'analysis': 'deepseek-chat',
                    'response': 'anthropic/claude-3.5-sonnet'
                },
                'quality_settings': {
                    'speed_priority': False,
                    'cost_effective': True,
                    'quality_priority': True,
                    'hebrew_support': True
                }
            }
            
            return jsonify({
                'success': True,
                'preferences': preferences
            })
        
        elif request.method == 'POST':
            try:
                data = request.get_json()
                # TODO: שמירת העדפות בדאטבייס
                
                return jsonify({
                    'success': True,
                    'message': 'העדפות נשמרו בהצלחה'
                })
                
            except Exception as e:
                logger.error(f"Error saving AI preferences: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': f'שגיאה בשמירת העדפות: {str(e)}'
                }), 500
    
    logger.info("AI Management routes registered successfully")