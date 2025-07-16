"""
Modern Professional Landing Page Template
Created for high-quality conversion-optimized landing pages with Unsplash images
"""

def get_modern_template():
    """Get the modern professional landing page template"""
    return '''<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ page.title }} - {{ brand.name }}</title>
  <meta name="description" content="{{ page.meta_description or page.description }}">
  <meta name="keywords" content="{{ page.meta_keywords }}">
  
  <!-- Open Graph -->
  <meta property="og:title" content="{{ page.title }} - {{ brand.name }}">
  <meta property="og:description" content="{{ page.meta_description or page.description }}">
  <meta property="og:image" content="{{ page.og_image or brand.logo_url }}">
  <meta property="og:url" content="{{ request.url }}">
  <meta property="og:type" content="website">
  
  <!-- Google Fonts -->
  <link href="https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  
  <style>
    * {
      margin: 0;
      padding: 0;
      box-sizing: border-box;
    }

    body {
      font-family: 'Heebo', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
      line-height: 1.6;
      color: #333;
      direction: rtl;
      overflow-x: hidden;
    }

    /* Hero Section */
    .hero {
      min-height: 100vh;
      background: linear-gradient(135deg, rgba(0, 0, 0, 0.6), rgba(0, 0, 0, 0.4)), 
                  url('https://images.unsplash.com/photo-1600585154340-be6161a56a0c?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1950&q=80');
      background-size: cover;
      background-position: center;
      background-attachment: fixed;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
      color: white;
      position: relative;
    }

    .hero-content {
      max-width: 800px;
      padding: 0 20px;
      z-index: 2;
    }

    .logo {
      width: 120px;
      height: 120px;
      border-radius: 50%;
      margin-bottom: 40px;
      border: 4px solid rgba(255, 255, 255, 0.8);
      object-fit: cover;
      box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
      animation: fadeInUp 1s ease-out;
    }

    .main-title {
      font-size: 3.5em;
      font-weight: 700;
      margin-bottom: 20px;
      text-shadow: 2px 2px 8px rgba(0, 0, 0, 0.7);
      animation: fadeInUp 1s ease-out 0.2s both;
    }

    .subtitle {
      font-size: 1.4em;
      margin-bottom: 20px;
      font-weight: 300;
      opacity: 0.95;
      animation: fadeInUp 1s ease-out 0.4s both;
    }

    .slogan {
      font-size: 1.8em;
      font-weight: 400;
      color: #FFD700;
      margin-bottom: 30px;
      text-shadow: 1px 1px 4px rgba(0, 0, 0, 0.5);
      animation: fadeInUp 1s ease-out 0.6s both;
    }

    .hero-description {
      font-size: 1.2em;
      margin-bottom: 40px;
      max-width: 600px;
      margin-left: auto;
      margin-right: auto;
      opacity: 0.9;
      animation: fadeInUp 1s ease-out 0.8s both;
    }

    /* CTA Button */
    .cta-button {
      display: inline-block;
      background: linear-gradient(45deg, #FF6B6B, #FF8E8E);
      color: white;
      text-decoration: none;
      padding: 20px 40px;
      border-radius: 50px;
      font-size: 1.3em;
      font-weight: 600;
      transition: all 0.3s ease;
      box-shadow: 0 10px 30px rgba(255, 107, 107, 0.4);
      position: relative;
      overflow: hidden;
      animation: fadeInUp 1s ease-out 1s both;
    }

    .cta-button::before {
      content: '';
      position: absolute;
      top: 0;
      left: -100%;
      width: 100%;
      height: 100%;
      background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
      transition: left 0.5s ease;
    }

    .cta-button:hover::before {
      left: 100%;
    }

    .cta-button:hover {
      transform: translateY(-3px);
      box-shadow: 0 15px 40px rgba(255, 107, 107, 0.5);
    }

    /* Contact Section */
    .contact-section {
      background: #f8f9fa;
      padding: 80px 0;
    }

    .container {
      max-width: 1200px;
      margin: 0 auto;
      padding: 0 20px;
    }

    .contact-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 40px;
      margin-bottom: 60px;
    }

    .contact-card {
      background: white;
      padding: 40px;
      border-radius: 20px;
      text-align: center;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
      transition: transform 0.3s ease;
    }

    .contact-card:hover {
      transform: translateY(-5px);
    }

    .contact-icon {
      font-size: 3em;
      margin-bottom: 20px;
    }

    .contact-title {
      font-size: 1.4em;
      font-weight: 600;
      margin-bottom: 10px;
      color: #333;
    }

    .contact-info {
      font-size: 1.1em;
      color: #666;
    }

    .contact-info a {
      color: #FF6B6B;
      text-decoration: none;
      transition: color 0.3s ease;
    }

    .contact-info a:hover {
      color: #FF8E8E;
    }

    /* Features Section */
    .features-section {
      padding: 80px 0;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;
    }

    .section-title {
      text-align: center;
      font-size: 2.5em;
      font-weight: 700;
      margin-bottom: 60px;
      text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.3);
    }

    .features-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 40px;
    }

    .feature-card {
      background: rgba(255, 255, 255, 0.1);
      padding: 40px;
      border-radius: 20px;
      text-align: center;
      backdrop-filter: blur(10px);
      transition: transform 0.3s ease;
    }

    .feature-card:hover {
      transform: translateY(-5px);
    }

    .feature-icon {
      font-size: 3em;
      margin-bottom: 20px;
    }

    .feature-title {
      font-size: 1.3em;
      font-weight: 600;
      margin-bottom: 15px;
    }

    /* Form Section */
    .form-section {
      background: #f8f9fa;
      padding: 80px 0;
    }

    .form-container {
      max-width: 600px;
      margin: 0 auto;
      background: white;
      padding: 50px;
      border-radius: 20px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.1);
    }

    .form-title {
      text-align: center;
      font-size: 2.2em;
      font-weight: 700;
      margin-bottom: 40px;
      color: #333;
    }

    .form-group {
      margin-bottom: 25px;
    }

    .form-input {
      width: 100%;
      padding: 15px 20px;
      border: 2px solid #e9ecef;
      border-radius: 10px;
      font-size: 16px;
      transition: border-color 0.3s ease;
      direction: rtl;
    }

    .form-input:focus {
      outline: none;
      border-color: #FF6B6B;
    }

    .form-textarea {
      width: 100%;
      padding: 15px 20px;
      border: 2px solid #e9ecef;
      border-radius: 10px;
      font-size: 16px;
      resize: vertical;
      min-height: 120px;
      direction: rtl;
      transition: border-color 0.3s ease;
    }

    .form-textarea:focus {
      outline: none;
      border-color: #FF6B6B;
    }

    .submit-button {
      width: 100%;
      background: linear-gradient(45deg, #FF6B6B, #FF8E8E);
      color: white;
      padding: 18px;
      border: none;
      border-radius: 10px;
      font-size: 1.2em;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.3s ease;
    }

    .submit-button:hover {
      transform: translateY(-2px);
      box-shadow: 0 10px 25px rgba(255, 107, 107, 0.3);
    }

    /* Footer */
    .footer {
      background: #333;
      color: white;
      text-align: center;
      padding: 40px 0;
      font-size: 1.1em;
    }

    /* Animations */
    @keyframes fadeInUp {
      from {
        opacity: 0;
        transform: translateY(30px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    /* Mobile Responsive */
    @media (max-width: 768px) {
      .main-title {
        font-size: 2.5em;
      }

      .hero-description {
        font-size: 1.1em;
      }

      .cta-button {
        padding: 16px 32px;
        font-size: 1.1em;
      }

      .contact-grid, .features-grid {
        grid-template-columns: 1fr;
      }

      .form-container {
        padding: 30px;
      }

      .section-title {
        font-size: 2em;
      }

      .hero {
        background-attachment: scroll;
      }
    }
  </style>
</head>
<body>
  <!-- Hero Section -->
  <section class="hero">
    <div class="hero-content">
      {% if brand.logo_url %}
      <img src="{{ brand.logo_url }}" alt="{{ brand.name }} Logo" class="logo" />
      {% elif page.hero_image_url %}
      <img src="{{ page.hero_image_url }}" alt="{{ brand.name }} Logo" class="logo" />
      {% else %}
      <div class="logo" style="background: linear-gradient(45deg, #FF6B6B, #FF8E8E); display: flex; align-items: center; justify-content: center; font-size: 2em; font-weight: bold; color: white;">{{ brand.name[:2] }}</div>
      {% endif %}

      <h1 class="main-title">{{ page.title }}</h1>
      
      {% if page.subtitle %}
      <h2 class="subtitle">{{ page.subtitle }}</h2>
      {% endif %}
      
      {% if brand.slogan %}
      <p class="slogan">{{ brand.slogan }}</p>
      {% endif %}
      
      <p class="hero-description">{{ page.description }}</p>

      <a href="{{ sms_link }}" class="cta-button">
        📱 {{ page.cta_text }}
      </a>
    </div>
  </section>

  <!-- Contact Section -->
  <section class="contact-section">
    <div class="container">
      <div class="contact-grid">
        {% if brand.contact_phone %}
        <div class="contact-card">
          <div class="contact-icon">📞</div>
          <div class="contact-title">צור קשר טלפוני</div>
          <div class="contact-info">
            <a href="tel:{{ brand.contact_phone }}">{{ brand.contact_phone }}</a>
          </div>
        </div>
        {% endif %}

        {% if brand.contact_email %}
        <div class="contact-card">
          <div class="contact-icon">✉️</div>
          <div class="contact-title">שלח אימייל</div>
          <div class="contact-info">
            <a href="mailto:{{ brand.contact_email }}">{{ brand.contact_email }}</a>
          </div>
        </div>
        {% endif %}

        {% if brand.website_url %}
        <div class="contact-card">
          <div class="contact-icon">🌐</div>
          <div class="contact-title">אתר האינטרנט</div>
          <div class="contact-info">
            <a href="{{ brand.website_url }}" target="_blank">בקר באתר שלנו</a>
          </div>
        </div>
        {% endif %}
      </div>

      {% if brand.address_line1 %}
      <div class="contact-card" style="max-width: 500px; margin: 0 auto;">
        <div class="contact-icon">📍</div>
        <div class="contact-title">המשרד שלנו</div>
        <div class="contact-info">{{ brand.address_line1 }}{% if brand.city %}, {{ brand.city }}{% endif %}</div>
      </div>
      {% endif %}
    </div>
  </section>

  <!-- Features Section -->
  {% if page.features %}
  <section class="features-section">
    <div class="container">
      <h2 class="section-title">השירותים שלנו</h2>
      <div class="features-grid">
        {% for feature in page.features %}
        <div class="feature-card">
          <div class="feature-icon">⭐</div>
          <div class="feature-title">{{ feature }}</div>
        </div>
        {% endfor %}
      </div>
    </div>
  </section>
  {% endif %}

  <!-- Form Section -->
  <section class="form-section">
    <div class="container">
      <div class="form-container">
        <h2 class="form-title">השאירו פרטים ונחזור אליכם</h2>
        <form action="/api/landing-pages/{{ page.id }}/submit" method="post">
          <div class="form-group">
            <input type="text" name="name" class="form-input" placeholder="שם מלא" required />
          </div>
          <div class="form-group">
            <input type="email" name="email" class="form-input" placeholder="כתובת אימייל" required />
          </div>
          <div class="form-group">
            <input type="tel" name="phone" class="form-input" placeholder="מספר טלפון" />
          </div>
          <div class="form-group">
            <textarea name="message" class="form-textarea" placeholder="איך נוכל לעזור לכם?" required></textarea>
          </div>
          <button type="submit" class="submit-button">שלח פנייה</button>
        </form>
      </div>
    </div>
  </section>

  <!-- Footer -->
  <footer class="footer">
    <div class="container">
      © 2025 {{ brand.name }} | כל הזכויות שמורות
    </div>
  </footer>
</body>
</html>'''