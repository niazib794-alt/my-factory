GRIPCO FACTORY: سیٹ اپ، اپ لوڈ اور استعمال

1. اپ لوڈ (GitHub، ریپوزٹری my-factory، روٹ میں)
   ZIP کی تمام فائلیں روٹ میں اپ لوڈ کریں، ساتھ tests/ اور fonts/ فولڈر بھی۔
   خاص طور پر یہ فائلیں ضروری ہیں:
   app.py، brains.py، engine.py، sheets.py، store.py، poster.py، config.py،
   jobcosting_v3.py، niches_phase_b.py، pin_copy.py، requirements.txt، packages.txt۔
   پھر Streamlit میں Reboot کریں۔

2. Secrets (Streamlit: Settings > Secrets)
   GEMINI_KEY_1، GEMINI_KEY_2، GEMINI_KEY_3، GROQ_KEY، GROQ_KEY_2، OPENROUTER_KEY،
   MISTRAL_KEY، COHERE_KEY، TAVILY_KEY۔ برانڈ کا نام BRAND_NAME سے بدلا جا سکتا ہے (اختیاری)۔
   Sidebar میں ہر کلید کے ساتھ Test دبا کر دیکھیں۔

3. چار پروڈکٹس، ہر ایک میں سات ٹیب (آخری ٹیب Charts)
   - جاب کاسٹنگ: Job Costing، Client Quote، Change Orders، Dashboard، Charts (ایک سٹیک کالم چارٹ)۔
   - ایکسٹرا ورک اپروول: Extra Work Log، Change Order Form، Job Summary، Dashboard، Charts۔
   - انوائس اینڈ پیمنٹ: Invoice Tracker، Follow-up Log، Customer Statement، Dashboard، Charts۔
   - آل ان ون بنڈل: Job Costing، Extra Work Log، Invoice Tracker، Dashboard، Charts (تین چارٹ: کالم، دو ڈونٹ)۔
   ہر پروڈکٹ لاک اور ان لاک، اور موبائل اور لیپ ٹاپ دونوں لے آؤٹ میں بنتا ہے۔

4. قیمت اور ڈسکاؤنٹ
   فیصد کا ڈسکاؤنٹ صرف اس وقت دکھایا جاتا ہے جب آپ اصل پچھلی قیمت خود درج کریں۔
   اگر پچھلی قیمت نہ ہو تو صرف "LAUNCH PRICE" لکھا جاتا ہے۔ کوئی فرضی قیمت نہیں دکھائی جاتی۔

5. ٹیسٹ (LibreOffice درکار)
   python3 -m unittest discover -s tests -v
   ٹیسٹ فارمولے، تالے، چارٹ، بنڈل، گیٹ، پیکیج، API کی گردش اور برانڈ کا نام جانچتے ہیں۔
   اگر LibreOffice نہ ہو تو متعلقہ ٹیسٹ SKIP ہوتے ہیں، PASS نہیں۔

6. ابھی ہاتھ سے چیک کریں
   Google Sheets اور Excel میں ہر پروڈکٹ کی LOCKED اور UNLOCKED فائل کھولیں، چارٹ دیکھیں،
   اور فون پر ایک فائل کا لے آؤٹ دیکھیں۔ یہ ٹیسٹ خودکار نہیں ہو سکتے۔
