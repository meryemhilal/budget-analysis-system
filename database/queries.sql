-- ============================================================
-- Şirket İçi Bütçe Planlama Sistemi — Analitik SQL Sorguları
-- ============================================================
-- Bu sorgular FP&A analistinin günlük kullanacağı temel sorgulardır.
-- SQLite uyumlu, PostgreSQL'e uyarlanabilir.
-- ============================================================


-- ============================================================
-- 1. DEPARTMAN BAZINDA AYLIK BÜTÇE SAPMASI
-- ============================================================
-- Finans ekibinin en temel raporu: her departman bu ay bütçesini
-- ne kadar aştı veya altında kaldı?

SELECT
    d.name AS departman,
    bp.year AS yil,
    bp.month AS ay,
    SUM(bp.planned_amount) AS planlanan,
    SUM(ba.actual_amount) AS gerceklesen,
    SUM(ba.actual_amount) - SUM(bp.planned_amount) AS sapma_tl,
    ROUND(
        (SUM(ba.actual_amount) - SUM(bp.planned_amount)) * 100.0
        / NULLIF(SUM(bp.planned_amount), 0),
        2
    ) AS sapma_yuzde,
    CASE
        WHEN SUM(ba.actual_amount) <= SUM(bp.planned_amount) THEN 'Favorable'
        ELSE 'Unfavorable'
    END AS durum
FROM budget_plan bp
JOIN budget_actuals ba
    ON bp.dept_id = ba.dept_id
    AND bp.category_id = ba.category_id
    AND bp.year = ba.year
    AND bp.month = ba.month
JOIN departments d ON bp.dept_id = d.id
WHERE bp.year = 2025
GROUP BY d.name, bp.year, bp.month
ORDER BY d.name, bp.month;


-- ============================================================
-- 2. EN ÇOK BÜTÇE AŞIMI YAPAN DEPARTMAN (YILLIK)
-- ============================================================
-- Üst yönetim sorusu: "Hangi departman bu yıl en çok bütçe aştı?"

SELECT
    d.name AS departman,
    SUM(bp.planned_amount) AS yillik_plan,
    SUM(ba.actual_amount) AS yillik_gerceklesen,
    SUM(ba.actual_amount) - SUM(bp.planned_amount) AS toplam_sapma,
    ROUND(
        (SUM(ba.actual_amount) - SUM(bp.planned_amount)) * 100.0
        / NULLIF(SUM(bp.planned_amount), 0),
        2
    ) AS sapma_yuzde
FROM budget_plan bp
JOIN budget_actuals ba
    ON bp.dept_id = ba.dept_id
    AND bp.category_id = ba.category_id
    AND bp.year = ba.year
    AND bp.month = ba.month
JOIN departments d ON bp.dept_id = d.id
WHERE bp.year = 2025
GROUP BY d.name
ORDER BY toplam_sapma DESC
LIMIT 3;


-- ============================================================
-- 3. SABİT vs DEĞİŞKEN GİDER ORANI
-- ============================================================
-- CFO'nun bilmek istediği: giderlerimizin ne kadarı sabit,
-- ne kadarı değişken? Sabit gider oranı yüksekse kriz döneminde
-- maliyet kısmak zordur.

SELECT
    bc.type AS gider_turu,
    SUM(ba.actual_amount) AS toplam_tutar,
    ROUND(
        SUM(ba.actual_amount) * 100.0
        / (SELECT SUM(actual_amount) FROM budget_actuals WHERE year = 2025),
        2
    ) AS oran_yuzde
FROM budget_actuals ba
JOIN budget_categories bc ON ba.category_id = bc.id
WHERE ba.year = 2025
GROUP BY bc.type;


-- ============================================================
-- 4. KATEGORİ BAZINDA KÜMÜLATİF BÜTÇE TAKİBİ
-- ============================================================
-- Finans müdürü: "Yılın ilk 6 ayında bütçenin ne kadarını harcadık?"

SELECT
    bc.name AS kategori,
    SUM(CASE WHEN bp.month <= 6 THEN bp.planned_amount ELSE 0 END) AS plan_h1,
    SUM(CASE WHEN bp.month <= 6 THEN ba.actual_amount ELSE 0 END) AS gercek_h1,
    SUM(bp.planned_amount) AS plan_yillik,
    ROUND(
        SUM(CASE WHEN bp.month <= 6 THEN ba.actual_amount ELSE 0 END) * 100.0
        / NULLIF(SUM(bp.planned_amount), 0),
        1
    ) AS butce_kullanim_orani
FROM budget_plan bp
JOIN budget_actuals ba
    ON bp.dept_id = ba.dept_id
    AND bp.category_id = ba.category_id
    AND bp.year = ba.year
    AND bp.month = ba.month
JOIN budget_categories bc ON bp.category_id = bc.id
WHERE bp.year = 2025
GROUP BY bc.name
ORDER BY butce_kullanim_orani DESC;


-- ============================================================
-- 5. YILSONU TAHMİNİ (FORECAST)
-- ============================================================
-- İlk 6 ayın ortalamasını alarak yılsonu tahmini yap.
-- Formül: YTD gerçekleşme + (aylık ortalama × kalan ay)

SELECT
    d.name AS departman,
    SUM(ba.actual_amount) AS ytd_gerceklesen,
    SUM(ba.actual_amount) / 6.0 AS aylik_ortalama,
    SUM(ba.actual_amount) + (SUM(ba.actual_amount) / 6.0 * 6) AS yilsonu_tahmini,
    (SELECT SUM(bp2.planned_amount)
     FROM budget_plan bp2
     WHERE bp2.dept_id = bp.dept_id AND bp2.year = 2025
    ) AS yillik_plan,
    ROUND(
        (SUM(ba.actual_amount) + (SUM(ba.actual_amount) / 6.0 * 6)
         - (SELECT SUM(bp2.planned_amount)
            FROM budget_plan bp2
            WHERE bp2.dept_id = bp.dept_id AND bp2.year = 2025)
        ) * 100.0
        / NULLIF(
            (SELECT SUM(bp2.planned_amount)
             FROM budget_plan bp2
             WHERE bp2.dept_id = bp.dept_id AND bp2.year = 2025), 0),
        2
    ) AS tahmini_sapma_yuzde
FROM budget_plan bp
JOIN budget_actuals ba
    ON bp.dept_id = ba.dept_id
    AND bp.category_id = ba.category_id
    AND bp.year = ba.year
    AND bp.month = ba.month
JOIN departments d ON bp.dept_id = d.id
WHERE bp.year = 2025 AND bp.month <= 6
GROUP BY d.name, bp.dept_id
ORDER BY tahmini_sapma_yuzde DESC;


-- ============================================================
-- 6. GELİR-GİDER DENGESİ
-- ============================================================
-- Net kar marjı takibi: toplam gelir vs toplam gider

SELECT
    r.year AS yil,
    r.month AS ay,
    SUM(r.actual_revenue) AS toplam_gelir,
    (SELECT SUM(ba2.actual_amount)
     FROM budget_actuals ba2
     WHERE ba2.year = r.year AND ba2.month = r.month
    ) AS toplam_gider,
    SUM(r.actual_revenue)
    - (SELECT SUM(ba2.actual_amount)
       FROM budget_actuals ba2
       WHERE ba2.year = r.year AND ba2.month = r.month
    ) AS net_kar,
    ROUND(
        (SUM(r.actual_revenue)
         - (SELECT SUM(ba2.actual_amount)
            FROM budget_actuals ba2
            WHERE ba2.year = r.year AND ba2.month = r.month)
        ) * 100.0
        / NULLIF(SUM(r.actual_revenue), 0),
        2
    ) AS kar_marji_yuzde
FROM revenue r
WHERE r.year = 2025
GROUP BY r.year, r.month
ORDER BY r.month;


-- ============================================================
-- 7. DEPARTMAN × KATEGORİ DETAY MATRİSİ
-- ============================================================
-- Drill-down analiz: her departmanın her kategorideki performansı

SELECT
    d.name AS departman,
    bc.name AS kategori,
    bc.type AS gider_turu,
    SUM(bp.planned_amount) AS planlanan,
    SUM(ba.actual_amount) AS gerceklesen,
    SUM(ba.actual_amount) - SUM(bp.planned_amount) AS sapma,
    ROUND(
        (SUM(ba.actual_amount) - SUM(bp.planned_amount)) * 100.0
        / NULLIF(SUM(bp.planned_amount), 0),
        2
    ) AS sapma_yuzde
FROM budget_plan bp
JOIN budget_actuals ba
    ON bp.dept_id = ba.dept_id
    AND bp.category_id = ba.category_id
    AND bp.year = ba.year
    AND bp.month = ba.month
JOIN departments d ON bp.dept_id = d.id
JOIN budget_categories bc ON bp.category_id = bc.id
WHERE bp.year = 2025
GROUP BY d.name, bc.name, bc.type
HAVING ABS(SUM(ba.actual_amount) - SUM(bp.planned_amount)) > 10000
ORDER BY ABS(sapma) DESC;
