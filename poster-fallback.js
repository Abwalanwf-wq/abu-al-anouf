/* Abu Al-Anouf poster fallback renderer v1.0
 * Call renderEditorialPoster(newsItem, containerElement) only when no verified original image is available.
 * Original source images must never be replaced by this fallback.
 */
(function (global) {
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function renderEditorialPoster(item, target) {
    if (!item || !target) return false;
    const image = item.image;
    const credit = String(item.image_credit || '');
    const verifiedOriginal = Boolean(image) && !/(توضيحي|أرشيف|ملصق|تصميم تحريري)/.test(credit);
    if (verifiedOriginal) return false; // keep the original story card/image path untouched
    const title = item.title || 'عنوان الخبر';
    const summary = item.summary || item.body || 'تفاصيل الخبر قيد المتابعة والتحقق.';
    const place = item.location || item.place || item.category || 'اليمن';
    const date = item.event_date || item.published_at || 'غير محدد';
    const source = item.source || 'المصدر مذكور في صفحة الخبر';
    target.innerHTML = `<article class="poster"><header class="brand"><img src="assets/branding/logo-network.webp" alt="شعار شبكة أبو الأنوف"><div><b>شبكة أبو الأنوف الإعلامية</b><small>النشرة اليمنية اليومية · الأخبار المستمرة</small></div><span class="tag">خبر من اليمن</span></header><section class="content"><div class="headline"><span class="place">${esc(place)}</span><h1>${esc(title)}</h1><h2>متابعة وتغطية موثقة</h2><p>${esc(summary)}</p></div><aside class="visual"><div class="visual-placeholder">تصميم تحريري للخبر<br><small>لا تتوفر صورة أصلية موثقة للواقعة</small></div></aside></section><footer><strong>التاريخ: ${esc(date)}</strong><span>المصدر: ${esc(source)}</span><em>تصميم تحريري توضيحي — ليس صورة أصلية للواقعة</em><small>www.abwalanwf-wq.github.io/abu-al-anouf</small></footer></article>`;
    return true;
  }
  global.renderEditorialPoster = renderEditorialPoster;
})(window);
