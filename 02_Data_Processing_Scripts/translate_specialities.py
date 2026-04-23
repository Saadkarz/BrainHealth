import json

def get_arabic_specialty(s):
    s_lower = s.lower()
    
    if "cardi" in s_lower or "قلب" in s:
        return "طب القلب والشرايين"
    if "dent" in s_lower or "stomat" in s_lower or "أسنان" in s or "فمو" in s:
        return "طب الأسنان"
    if "derm" in s_lower or "جلد" in s or "شعر" in s:
        return "طب الأمراض الجلدية"
    if "gyn" in s_lower or "نسائ" in s or "توليد" in s or "حمل" in s or "إنجاب" in s or "رضاع" in s or "مبايض" in s:
        return "طب النساء والتوليد"
    if "gastr" in s_lower or "digest" in s_lower or "هضم" in s or "hepat" in s_lower or "hépat" in s_lower or "كبد" in s or "باطن" in s:
        # Baten could be internal medicine but usually refers to digestive in darija common talk, however let's differentiate
        if "internal" in s_lower or "باطني" in s or "interne" in s_lower:
            return "الطب الباطني"
        return "طب الجهاز الهضمي"
    if "internal" in s_lower or "باطني" in s or "interne" in s_lower:
        return "الطب الباطني"
    if "neuro" in s_lower or "عصب" in s or "نخاع" in s:
        return "طب الأعصاب"
    if "ophthal" in s_lower or "opht" in s_lower or "عيون" in s or "بصر" in s:
        return "طب العيون"
    if "ortho" in s_lower or "عظام" in s or "مفاصل" in s or "rheum" in s_lower or "روماتيزم" in s or "عمود" in s:
        return "طب العظام والمفاصل"
    if "pediatr" in s_lower or "أطفال" in s:
        return "طب الأطفال"
    if "psych" in s_lower or "mental" in s_lower or "نفسي" in s or "عقلي" in s or "إدمان" in s or "addict" in s_lower:
        return "الطب النفسي"
    if "endocrin" in s_lower or "diabet" in s_lower or "غدد" in s or "سكري" in s or "هرمون" in s:
        return "طب الغدد والسكري"
    if "allerg" in s_lower or "immun" in s_lower or "حساسي" in s or "مناع" in s:
        return "طب الحساسية والمناعة"
    if "general" in s_lower or "général" in s_lower or "عام" in s or "primary" in s_lower or "family" in s_lower:
        return "الطب العام"
    if "oncol" in s_lower or "أورام" in s or "cancer" in s_lower or "سرطان" in s:
        return "طب الأورام"
    if "oto" in s_lower or "أذن" in s or "حنجر" in s or "أنف" in s or "نطق" in s or "سمع" in s:
        return "طب الأذن والأنف والحنجرة"
    if "pneum" in s_lower or "respirat" in s_lower or "صدر" in s or "تنفس" in s or "رئة" in s:
        return "طب الأمراض الصدرية"
    if "urol" in s_lower or "بولي" in s or "كلى" in s or "kidney" in s_lower or "مثانة" in s or "بروستاتا" in s or "تناسلي" in s or "ذكر" in s or "رجال" in s or "جنسي" in s:
        return "طب المسالك البولية والتناسلية"
    if "hematol" in s_lower or "دم" in s or "blood" in s_lower or "hémat" in s_lower:
        return "طب أمراض الدم"
    if "diet" in s_lower or "nutrit" in s_lower or "تغذي" in s or "غذاء" in s or "سمنة" in s or "aliment" in s_lower:
        return "طب التغذية"
    if "anesthes" in s_lower or "تخدير" in s:
        return "طب التخدير"
    if "surg" in s_lower or "chirurg" in s_lower or "جراح" in s:
        return "الجراحة العامة"
    if "infectious" in s_lower or "معدي" in s:
        return "طب الأمراض المعدية"
    if "veter" in s_lower or "بيطر" in s:
        return "الطب البيطري"
    if "toxic" in s_lower or "سموم" in s:
        return "علم السموم"
    if "genetic" in s_lower or "génét" in s_lower or "وراثي" in s:
        return "الطب الوراثي"
    if "physical" in s_lower or "طبيعي" in s:
        return "العلاج الطبيعي"
    if "neck" in s_lower or "عنق" in s:
        return "طب الأذن والأنف والحنجرة"
    if "صحة" in s or "رعاية" in s:
        return "الطب العام"
    
    # Default fallback
    if not s.strip():
        return "الطب العام"
    
    return "الطب العام" # Any unmapped string becomes General Medicine to be safe

FILE_PATH = "Cleaned_and_processed_darija_combined.json"

with open(FILE_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)

updated_count = 0
for item in data:
    old_spec = item.get("speciality", "")
    new_spec = get_arabic_specialty(old_spec)
    
    if old_spec != new_spec:
        item["speciality"] = new_spec
        updated_count += 1

with open(FILE_PATH, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"✅ Successfully translated and standardized {updated_count} specialties into pure Moroccan Darija / Arabic.")
