export type Lang = 'en' | 'ar'

const dict = {
  en: {
    tagline: 'One Platform. Every File. Endless Possibilities.',
    home: 'Home', convert: 'Convert', pdf: 'PDF Tools', preview: 'Preview',
    ai: 'AI Assistant', ocr: 'OCR', files: 'My Files', history: 'History', settings: 'Settings', editor: 'Editor',
    dropHere: 'Drag & drop files here', or: 'or', browse: 'Browse files',
    maxNote: 'Up to 25 MB per file. Files are deleted automatically after 24 hours.',
    recent: 'Recent files', stats: 'Usage statistics', uploads: 'Uploads', processed: 'Processed files',
    actions: 'Total actions', quickTools: 'Quick tools',
    download: 'Download', delete: 'Delete', rename: 'Rename', open: 'Open',
    noFiles: 'No files yet. Upload something to get started.',
    search: 'Search files…',
  },
  ar: {
    tagline: 'منصة واحدة. كل ملف. إمكانيات بلا حدود.',
    home: 'الرئيسية', convert: 'تحويل', pdf: 'أدوات PDF', preview: 'معاينة',
    ai: 'المساعد الذكي', ocr: ' OCR استخراج نص', files: 'ملفاتي', history: 'السجل', settings: 'الإعدادات', editor: 'المحرر',
    dropHere: 'اسحب الملفات وأفلتها هنا', or: 'أو', browse: 'تصفح الملفات',
    maxNote: 'حتى 25 ميجا للملف. تُحذف الملفات تلقائيا بعد 24 ساعة.',
    recent: 'الملفات الأخيرة', stats: 'إحصائيات الاستخدام', uploads: 'المرفوعات', processed: 'الملفات المعالجة',
    actions: 'إجمالي العمليات', quickTools: 'أدوات سريعة',
    download: 'تنزيل', delete: 'حذف', rename: 'إعادة تسمية', open: 'فتح',
    noFiles: 'لا توجد ملفات بعد. ارفع ملفا للبدء.',
    search: 'ابحث في الملفات…',
  },
}
export const t = (lang: Lang, key: keyof typeof dict['en']) => dict[lang][key]
