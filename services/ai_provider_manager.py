"""
🤖 מנהל ספקי AI מתקדם עם תמיכה ב-OpenRouter ו-DeepSeek
=============================================================

מערכת מקיפה לניהול ספקי LLM מרובים עם יכולות בחירת מודלים דינמית,
מעקב ביצועים, ו-fallback אוטומטי.

Features:
- תמיכה ב-DeepSeek (ספק קיים)
- תמיכה ב-OpenRouter עם מגוון רחב של מודלים
- בחירת מודל דינמית על בסיס סוג המשימה
- מעקב ביצועים ועלויות
- fallback אוטומטי בין ספקים

Created: 2025-08-10
Author: SMS AI Dashboard System
"""

import os
import logging
import json
import requests
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)

class ProviderType(Enum):
    """סוגי ספקי AI"""
    DEEPSEEK = "deepseek"
    OPENROUTER = "openrouter"

class TaskType(Enum):
    """סוגי משימות AI"""
    MESSAGE_ANALYSIS = "message_analysis"
    RESPONSE_GENERATION = "response_generation"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    BUSINESS_CLASSIFICATION = "business_classification"
    INTENT_DETECTION = "intent_detection"

@dataclass
class ModelConfig:
    """הגדרות מודל AI"""
    provider: ProviderType
    model_id: str
    display_name: str
    max_tokens: int
    temperature: float
    cost_per_1k_tokens: float
    strengths: List[str]
    best_for_tasks: List[TaskType]
    is_available: bool = True

@dataclass
class ProviderConfig:
    """הגדרות ספק AI"""
    provider_type: ProviderType
    api_key: str
    api_url: str
    default_model: str
    available_models: List[ModelConfig]
    is_enabled: bool = True
    fallback_order: int = 1

class AIProviderManager:
    """
    מנהל ספקי AI מתקדם
    """
    
    def __init__(self):
        self.providers = {}
        self.performance_stats = {}
        self.model_catalog = {}
        self._initialize_providers()
        self._load_model_catalog()
        logger.info(f"AI Provider Manager initialized with {len(self.providers)} providers")
    
    def update_provider_config(self, provider_type: ProviderType, config_updates: Dict):
        """עדכון קונפיגורציה של ספק"""
        try:
            if provider_type in self.providers:
                provider_config = self.providers[provider_type]
                
                # עדכון מפתח API אם נתן
                if 'api_key' in config_updates:
                    provider_config.api_key = config_updates['api_key']
                    logger.info(f"Updated API key for {provider_type.value}")
                
                # עדכון זמינות אם נתן
                if 'enabled' in config_updates:
                    provider_config.is_enabled = config_updates['enabled']
                    logger.info(f"Updated enabled status for {provider_type.value}: {config_updates['enabled']}")
                
                return True
            else:
                logger.warning(f"Provider {provider_type.value} not found for config update")
                return False
                
        except Exception as e:
            logger.error(f"Error updating provider config: {str(e)}")
            return False
    
    def _initialize_providers(self):
        """אתחול ספקי AI"""
        
        # DeepSeek Provider
        deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
        if deepseek_key:
            self.providers[ProviderType.DEEPSEEK] = ProviderConfig(
                provider_type=ProviderType.DEEPSEEK,
                api_key=deepseek_key,
                api_url=os.environ.get("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions"),
                default_model="deepseek-chat",
                available_models=[
                    ModelConfig(
                        provider=ProviderType.DEEPSEEK,
                        model_id="deepseek-chat",
                        display_name="DeepSeek Chat",
                        max_tokens=4000,
                        temperature=0.3,
                        cost_per_1k_tokens=0.001,
                        strengths=["Hebrew", "Code", "Reasoning"],
                        best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
                    ),
                    ModelConfig(
                        provider=ProviderType.DEEPSEEK,
                        model_id="deepseek-coder",
                        display_name="DeepSeek Coder",
                        max_tokens=4000,
                        temperature=0.1,
                        cost_per_1k_tokens=0.001,
                        strengths=["Code", "Technical"],
                        best_for_tasks=[TaskType.INTENT_DETECTION]
                    )
                ],
                fallback_order=1  # עדיפות שנייה
            )
            logger.info("DeepSeek provider initialized")
        
        # OpenRouter Provider - ספק ברירת המחדל
        openrouter_key = os.environ.get("OPENROUTER_API_KEY", "")
        self.providers[ProviderType.OPENROUTER] = ProviderConfig(
            provider_type=ProviderType.OPENROUTER,
            api_key=openrouter_key,
            api_url=os.environ.get("OPENROUTER_API_URL", "https://openrouter.ai/api/v1/chat/completions"),
            default_model="anthropic/claude-3.5-sonnet",
            available_models=self._get_openrouter_models(),
            fallback_order=0,  # ברירת מחדל ראשונה
            is_enabled=True  # מופעל כברירת מחדל
        )
        logger.info(f"OpenRouter provider initialized as DEFAULT provider (enabled: True, has_key: {bool(openrouter_key)})")
    
    def _get_openrouter_models(self) -> List[ModelConfig]:
        """רשימת מודלים מקיפה זמינים ב-OpenRouter"""
        return [
            # Claude Models - הטובים ביותר לעברית וניתוח
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="anthropic/claude-3.5-sonnet",
                display_name="Claude 3.5 Sonnet (מומלץ)",
                max_tokens=8192,
                temperature=0.3,
                cost_per_1k_tokens=0.003,
                strengths=["Reasoning", "Analysis", "Hebrew", "Professional", "Best Quality"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.RESPONSE_GENERATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="anthropic/claude-3-opus",
                display_name="Claude 3 Opus (פרמיום)",
                max_tokens=8192,
                temperature=0.3,
                cost_per_1k_tokens=0.015,
                strengths=["Premium Quality", "Complex Reasoning", "Hebrew", "Advanced"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.RESPONSE_GENERATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="anthropic/claude-3-haiku",
                display_name="Claude 3 Haiku (מהיר)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.00025,
                strengths=["Speed", "Cost-effective", "Hebrew", "Quick Response"],
                best_for_tasks=[TaskType.SENTIMENT_ANALYSIS, TaskType.INTENT_DETECTION]
            ),
            
            # OpenAI GPT Models
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="openai/gpt-4o",
                display_name="GPT-4o (אחרון)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.005,
                strengths=["Latest", "Multimodal", "Hebrew", "Advanced Reasoning"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="openai/gpt-4-turbo",
                display_name="GPT-4 Turbo",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.01,
                strengths=["Reasoning", "Code", "Creative", "Hebrew"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.RESPONSE_GENERATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="openai/gpt-4o-mini",
                display_name="GPT-4o Mini (מהיר)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.00015,
                strengths=["Speed", "Cost-effective", "Hebrew", "Balanced"],
                best_for_tasks=[TaskType.SENTIMENT_ANALYSIS, TaskType.INTENT_DETECTION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="openai/gpt-3.5-turbo",
                display_name="GPT-3.5 Turbo (חסכוני)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.0015,
                strengths=["Cost-effective", "Speed", "General Purpose", "Reliable"],
                best_for_tasks=[TaskType.SENTIMENT_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
            ),
            
            # Google Gemini Models
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="google/gemini-pro-1.5",
                display_name="Gemini Pro 1.5",
                max_tokens=8192,
                temperature=0.3,
                cost_per_1k_tokens=0.00125,
                strengths=["Large Context", "Multilingual", "Analysis", "Cost-effective"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="google/gemini-flash-1.5",
                display_name="Gemini Flash 1.5 (אולטרא מהיר)",
                max_tokens=8192,
                temperature=0.3,
                cost_per_1k_tokens=0.000075,
                strengths=["Ultra Speed", "Very Cost-effective", "Multilingual", "Real-time"],
                best_for_tasks=[TaskType.SENTIMENT_ANALYSIS, TaskType.INTENT_DETECTION]
            ),
            
            # Meta Llama Models
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="meta-llama/llama-3.1-405b-instruct",
                display_name="Llama 3.1 405B (הגדול ביותר)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.005,
                strengths=["Largest Model", "Open Source", "Complex Reasoning", "Advanced"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.RESPONSE_GENERATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="meta-llama/llama-3.1-70b-instruct",
                display_name="Llama 3.1 70B (מאוזן)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.0009,
                strengths=["Open Source", "Balanced", "Cost-effective", "Good Performance"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="meta-llama/llama-3.1-8b-instruct",
                display_name="Llama 3.1 8B (קל ומהיר)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.00007,
                strengths=["Very Fast", "Very Cost-effective", "Open Source", "Lightweight"],
                best_for_tasks=[TaskType.SENTIMENT_ANALYSIS, TaskType.INTENT_DETECTION]
            ),
            
            # Mistral Models (אירופיים)
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="mistralai/mistral-large-2407",
                display_name="Mistral Large 2407",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.004,
                strengths=["European", "Professional", "Code", "Reasoning"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.RESPONSE_GENERATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="mistralai/mistral-nemo",
                display_name="Mistral Nemo 12B (חסכוני)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.0003,
                strengths=["Cost-effective", "European", "Fast", "Code"],
                best_for_tasks=[TaskType.BUSINESS_CLASSIFICATION, TaskType.SENTIMENT_ANALYSIS]
            ),
            
            # מודלים מיוחדים
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="perplexity/llama-3.1-sonar-huge-128k-online",
                display_name="Perplexity Sonar (מחובר לאינטרנט)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.005,
                strengths=["Real-time Info", "Search", "Current Events", "Large Context"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="qwen/qwen-2.5-72b-instruct",
                display_name="Qwen 2.5 72B (רב-לשוני)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.0009,
                strengths=["Multilingual", "Asian Languages", "Recent", "Cost-effective"],
                best_for_tasks=[TaskType.MESSAGE_ANALYSIS, TaskType.SENTIMENT_ANALYSIS]
            ),
            ModelConfig(
                provider=ProviderType.OPENROUTER,
                model_id="deepseek/deepseek-chat",
                display_name="DeepSeek Chat (דרך OpenRouter)",
                max_tokens=4096,
                temperature=0.3,
                cost_per_1k_tokens=0.00014,
                strengths=["Very Cost-effective", "Hebrew", "Fast", "Alternative Access"],
                best_for_tasks=[TaskType.SENTIMENT_ANALYSIS, TaskType.BUSINESS_CLASSIFICATION]
            )
        ]
    
    def _load_model_catalog(self):
        """טעינת קטלוג מודלים למיפוי מהיר"""
        for provider_config in self.providers.values():
            for model in provider_config.available_models:
                self.model_catalog[model.model_id] = model
    
    def get_best_model_for_task(self, task_type: TaskType, 
                               preferences: Dict = None) -> Optional[ModelConfig]:
        """
        בחירת המודל הטוב ביותר למשימה נתונה
        
        Args:
            task_type: סוג המשימה
            preferences: העדפות כמו מהירות, עלות, איכות
            
        Returns:
            ModelConfig: המודל הטוב ביותר או None
        """
        suitable_models = []
        
        # איסוף מודלים מתאימים
        for provider_config in self.providers.values():
            if not provider_config.is_enabled:
                continue
                
            for model in provider_config.available_models:
                if (model.is_available and 
                    task_type in model.best_for_tasks):
                    suitable_models.append(model)
        
        if not suitable_models:
            # fallback למודל ברירת מחדל
            return self._get_default_model()
        
        # מיון לפי העדפות
        if preferences:
            suitable_models = self._sort_by_preferences(suitable_models, preferences)
        
        return suitable_models[0] if suitable_models else None
    
    def _sort_by_preferences(self, models: List[ModelConfig], 
                           preferences: Dict) -> List[ModelConfig]:
        """מיון מודלים לפי העדפות"""
        
        def model_score(model: ModelConfig) -> float:
            score = 0.0
            
            # העדפת מהירות
            if preferences.get("speed", False):
                if "Speed" in model.strengths:
                    score += 3.0
                if model.cost_per_1k_tokens < 0.001:
                    score += 2.0
            
            # העדפת עלות נמוכה
            if preferences.get("cost_effective", False):
                if model.cost_per_1k_tokens < 0.001:
                    score += 3.0
                if "Cost-effective" in model.strengths:
                    score += 2.0
            
            # העדפת איכות
            if preferences.get("quality", False):
                if "Reasoning" in model.strengths:
                    score += 3.0
                if model.max_tokens > 4000:
                    score += 2.0
            
            # העדפת עברית
            if preferences.get("hebrew_support", False):
                if "Hebrew" in model.strengths:
                    score += 4.0
                if "Multilingual" in model.strengths:
                    score += 2.0
            
            return score
        
        return sorted(models, key=model_score, reverse=True)
    
    def _get_default_model(self) -> Optional[ModelConfig]:
        """קבלת מודל ברירת מחדל - OpenRouter קודם"""
        # עדיפות ל-OpenRouter כברירת מחדל
        for provider_type in [ProviderType.OPENROUTER, ProviderType.DEEPSEEK]:
            if provider_type in self.providers:
                provider_config = self.providers[provider_type]
                if provider_config.is_enabled and provider_config.available_models:
                    # מחזיר את המודל הראשון (Claude 3.5 Sonnet ב-OpenRouter)
                    return provider_config.available_models[0]
        return None
    
    def toggle_provider(self, provider_name: str, enabled: bool) -> bool:
        """הפעלה או השבתה של ספק"""
        try:
            # המרת שם לטיפוס
            provider_type = None
            for p_type in ProviderType:
                if p_type.value == provider_name.lower():
                    provider_type = p_type
                    break
            
            if provider_type and provider_type in self.providers:
                self.providers[provider_type].is_enabled = enabled
                logger.info(f"Provider {provider_type.value} {'enabled' if enabled else 'disabled'}")
                return True
            else:
                logger.warning(f"Provider {provider_name} not found")
                return False
        except Exception as e:
            logger.error(f"Error toggling provider {provider_name}: {str(e)}")
            return False
    
    def configure_api_key(self, provider_name: str, api_key: str) -> bool:
        """הגדרת מפתח API לספק"""
        try:
            # המרת שם לטיפוס
            provider_type = None
            for p_type in ProviderType:
                if p_type.value == provider_name.lower():
                    provider_type = p_type
                    break
            
            if provider_type and provider_type in self.providers:
                self.providers[provider_type].api_key = api_key
                logger.info(f"Updated API key for {provider_type.value}")
                return True
            else:
                logger.warning(f"Provider {provider_name} not found")
                return False
        except Exception as e:
            logger.error(f"Error configuring API key for {provider_name}: {str(e)}")
            return False
    
    def configure_default_model(self, provider_name: str, model_id: str) -> bool:
        """הגדרת מודל ברירת מחדל לספק"""
        try:
            # המרת שם לטיפוס
            provider_type = None
            for p_type in ProviderType:
                if p_type.value == provider_name.lower():
                    provider_type = p_type
                    break
            
            if provider_type and provider_type in self.providers:
                # בדיקה שהמודל קיים ברשימת המודלים הזמינים
                available_model_ids = [model.model_id for model in self.providers[provider_type].available_models]
                if model_id in available_model_ids:
                    self.providers[provider_type].default_model = model_id
                    logger.info(f"Updated default model for {provider_type.value}: {model_id}")
                    return True
                else:
                    logger.warning(f"Model {model_id} not found in available models for {provider_name}")
                    return False
            else:
                logger.warning(f"Provider {provider_name} not found")
                return False
        except Exception as e:
            logger.error(f"Error configuring default model for {provider_name}: {str(e)}")
            return False
    
    def enable_provider(self, provider_type: ProviderType, enabled: bool) -> bool:
        """הפעלה/כיבוי ספק AI"""
        try:
            if provider_type in self.providers:
                self.providers[provider_type].is_enabled = enabled
                logger.info(f"Provider {provider_type.value} {'enabled' if enabled else 'disabled'}")
                return True
            else:
                logger.warning(f"Provider {provider_type.value} not found")
                return False
        except Exception as e:
            logger.error(f"Error enabling/disabling provider: {str(e)}")
            return False
    
    def call_ai_api(self, prompt: str, model_config: ModelConfig = None,
                   system_prompt: str = None, **kwargs) -> Optional[Dict]:
        """
        קריאה ל-API של ספק AI
        
        Args:
            prompt: ההנחיה/שאלה
            model_config: הגדרות המודל (אוטומטי אם לא מסופק)
            system_prompt: הנחיה מערכת
            **kwargs: פרמטרים נוספים
            
        Returns:
            Dict: תגובת ה-API או None במקרה של כשל
        """
        if not model_config:
            model_config = self.get_best_model_for_task(
                TaskType.MESSAGE_ANALYSIS,
                {"hebrew_support": True, "quality": True}
            )
        
        if not model_config:
            logger.error("No suitable model found")
            return None
        
        provider_config = self.providers.get(model_config.provider)
        if not provider_config:
            logger.error(f"Provider {model_config.provider} not found")
            return None
        
        start_time = time.time()
        
        try:
            # הכנת הודעות
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            # הכנת payload
            payload = {
                "model": model_config.model_id,
                "messages": messages,
                "temperature": kwargs.get("temperature", model_config.temperature),
                "max_tokens": kwargs.get("max_tokens", model_config.max_tokens)
            }
            
            # הכנת headers
            headers = {
                "Authorization": f"Bearer {provider_config.api_key}",
                "Content-Type": "application/json"
            }
            
            # הוספת headers ייחודיים ל-OpenRouter
            if model_config.provider == ProviderType.OPENROUTER:
                headers["HTTP-Referer"] = "https://sms4bizz.top"
                headers["X-Title"] = "SMS AI Dashboard"
            
            # ביצוע הקריאה עם timeout קצר למניעת תקיעות
            response = requests.post(
                provider_config.api_url,
                headers=headers,
                json=payload,
                timeout=10  # קיצור ל-10 שניות למניעת WORKER TIMEOUT
            )
            response.raise_for_status()
            
            # עיבוד התגובה
            data = response.json()
            response_time = time.time() - start_time
            
            # עדכון סטטיסטיקות
            self._update_performance_stats(model_config, response_time, True)
            
            if 'choices' in data and len(data['choices']) > 0:
                result = data['choices'][0]['message']
                result['model_used'] = model_config.model_id
                result['provider'] = model_config.provider.value
                result['response_time'] = response_time
                return result
            
            logger.warning(f"Unexpected response format from {model_config.provider.value}")
            return None
            
        except requests.exceptions.RequestException as e:
            response_time = time.time() - start_time
            self._update_performance_stats(model_config, response_time, False)
            logger.error(f"API request failed for {model_config.provider.value}: {str(e)}")
            
            # נסיון fallback
            if model_config:
                return self._try_fallback(prompt, model_config, system_prompt, **kwargs)
            return None
        
        except Exception as e:
            response_time = time.time() - start_time
            self._update_performance_stats(model_config, response_time, False)
            logger.error(f"Error calling {model_config.provider.value} API: {str(e)}")
            return None
    
    def _try_fallback(self, prompt: str, failed_model: ModelConfig,
                     system_prompt: str = None, **kwargs) -> Optional[Dict]:
        """נסיון fallback למודל אחר"""
        
        # מציאת ספק fallback
        for provider_type, provider_config in self.providers.items():
            if (provider_type != failed_model.provider and 
                provider_config.is_enabled and 
                provider_config.available_models):
                
                fallback_model = provider_config.available_models[0]
                logger.info(f"Trying fallback to {fallback_model.model_id}")
                
                # יש לוודא שלא ניכנס לרקורסיה אינסופית
                if 'fallback_attempt' not in kwargs:
                    kwargs['fallback_attempt'] = True
                    return self.call_ai_api(
                        prompt, fallback_model, system_prompt, **kwargs
                    )
        
        logger.error("No fallback provider available")
        return None
    
    def _update_performance_stats(self, model_config: ModelConfig, 
                                 response_time: float, success: bool):
        """עדכון סטטיסטיקות ביצועים"""
        model_id = model_config.model_id
        
        if model_id not in self.performance_stats:
            self.performance_stats[model_id] = {
                "total_calls": 0,
                "successful_calls": 0,
                "total_response_time": 0.0,
                "avg_response_time": 0.0,
                "success_rate": 0.0,
                "last_used": None
            }
        
        stats = self.performance_stats[model_id]
        stats["total_calls"] += 1
        stats["total_response_time"] += response_time
        stats["avg_response_time"] = stats["total_response_time"] / stats["total_calls"]
        stats["last_used"] = datetime.now()
        
        if success:
            stats["successful_calls"] += 1
        
        stats["success_rate"] = stats["successful_calls"] / stats["total_calls"]
    
    def get_available_models(self) -> List[Dict]:
        """קבלת רשימת מודלים זמינים לממשק המשתמש"""
        models = []
        
        for provider_config in self.providers.values():
            if not provider_config.is_enabled:
                continue
                
            for model in provider_config.available_models:
                if model.is_available:
                    models.append({
                        "id": model.model_id,
                        "display_name": model.display_name,
                        "provider": model.provider.value,
                        "strengths": model.strengths,
                        "cost_per_1k": model.cost_per_1k_tokens,
                        "max_tokens": model.max_tokens,
                        "best_for": [task.value for task in model.best_for_tasks]
                    })
        
        return models
    
    def get_performance_report(self) -> Dict:
        """דוח ביצועים של המודלים"""
        return {
            "providers_status": {
                provider_type.value: {
                    "enabled": config.is_enabled,
                    "models_count": len(config.available_models),
                    "api_configured": bool(config.api_key)
                }
                for provider_type, config in self.providers.items()
            },
            "model_performance": self.performance_stats,
            "total_models": len(self.model_catalog),
            "last_updated": datetime.now().isoformat()
        }
    
    def set_model_availability(self, model_id: str, is_available: bool):
        """עדכון זמינות מודל"""
        if model_id in self.model_catalog:
            self.model_catalog[model_id].is_available = is_available
            logger.info(f"Model {model_id} availability set to {is_available}")
    
    def enable_provider(self, provider_type: ProviderType, enabled: bool = True):
        """הפעלה/כיבוי ספק"""
        if provider_type in self.providers:
            self.providers[provider_type].is_enabled = enabled
            logger.info(f"Provider {provider_type.value} {'enabled' if enabled else 'disabled'}")


# יצירת מופע גלובלי
ai_provider_manager = AIProviderManager()

def get_ai_response(prompt: str, task_type: TaskType = TaskType.MESSAGE_ANALYSIS,
                   model_id: str = None, preferences: Dict = None, 
                   system_prompt: str = None) -> Optional[Dict]:
    """
    פונקציה נוחה לקבלת תגובת AI
    
    Args:
        prompt: ההנחיה
        task_type: סוג המשימה
        model_id: מזהה מודל ספציפי (אופציונלי)
        preferences: העדפות למודל
        system_prompt: הנחיית מערכת
        
    Returns:
        Dict: תגובת AI
    """
    if model_id and model_id in ai_provider_manager.model_catalog:
        model_config = ai_provider_manager.model_catalog[model_id]
    else:
        model_config = ai_provider_manager.get_best_model_for_task(
            task_type, preferences or {"hebrew_support": True}
        )
    
    return ai_provider_manager.call_ai_api(prompt, model_config, system_prompt)