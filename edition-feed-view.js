/* Live newsroom and archive share the same ranking and duplicate rules. */
(function (root) {
  'use strict';
  const allowed = new Set(['verified','official','attributed','editorial','attributed_primary_interview_with_secondary_context','multi_source_with_local_attribution','official_report_with_followup_attribution','attributed_official_military_statement','official_un_humanitarian_update','official_statement_cross_published','attributed_local_and_military_sources','official_report_preliminary','official_statement_with_attributed_statistics','attributed_discrepancy','satellite_imagery_analysis_attributed']);
  function read(items, base, now) {
    const seenTitles = new Set();
    const seenInternalUrls = new Set();
    const siteOrigin = String(base).replace(/^(https?:\/\/[^/]+).*$/, '$1');
    return (Array.isArray(items) ? items : []).map(item => {
      if (!item || item.status !== 'published' || !allowed.has(item.verification) ||
          typeof item.title !== 'string' || !item.title.trim() || !item.source ||
          typeof item.url !== 'string' || !item.url.trim()) return null;
      const ts = Date.parse(item.published_at);
      if (!Number.isFinite(ts) || ts > now) return null;
      let url;
      try { url = new URL(item.url, base); } catch { return null; }
      if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) return null;
      if (url.origin === new URL(base).origin && !url.hash && /^issue\d+-newsletter\.html$/.test(url.pathname.split('/').pop())) return null;
      for (const name of [...url.searchParams.keys()]) {
        if (/^utm_/i.test(name) || /^(fbclid|gclid)$/i.test(name)) url.searchParams.delete(name);
      }
      const section = ['newsletter','newspaper','analysis'].includes(item.section) ? item.section :
        url.origin === new URL(base).origin && /(?:-newspaper|\/newspaper)\.html$/.test(url.pathname) ? 'newspaper' :
        url.origin === new URL(base).origin && /(?:-analysis|\/analysis)\.html$/.test(url.pathname) ? 'analysis' : 'newsletter';
      return {...item, url: url.href, section, ts};
    }).filter(Boolean).sort((a,b)=>b.ts-a.ts).filter(item => {
      const title = item.title.trim().normalize('NFKC');
      const internal = item.url.startsWith(siteOrigin + '/');
      if (seenTitles.has(title) || (internal && seenInternalUrls.has(item.url))) return false;
      seenTitles.add(title);
      if (internal) seenInternalUrls.add(item.url);
      return true;
    });
  }
  root.AANLiveFeed = { read };
})(window);
