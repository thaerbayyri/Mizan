# حارس تسلسل العمليات: فهرس ملفات المهام

آخر تحديث: 21 تشرين الثاني 2026 · @bmt

كل ملف في هذا المجلد مهمة واحدة مستقلة، وفيه: العنوان، والعضو المسؤول، وما يجب أن يجهز قبلها، وخطوات التنفيذ، والبرومبت كاملاً جاهزاً للصق في وكيل البرمجة، وأوامر التحقق، ومن ينتظر هذه المهمة.

**قاعدة:** نفّذ مهامك بالترتيب المكتوب تحت اسمك، ولا تبدأ مهمة قبل أن تُدمج المهام التي تعتمد عليها في `main`.

## حسب العضو

### SEC-4 (ثائر): القائد، الفريق الأحمر والتكامل

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-A** · هيكل المستودع (M0) | 0 | [`phase0/P0-A_SEC-4_repo-skeleton.md`](phase0/P0-A_SEC-4_repo-skeleton.md) |
| 2 | **P0-B** · ملف العقود المشتركة | 0 | [`phase0/P0-B_SEC-4_contracts.md`](phase0/P0-B_SEC-4_contracts.md) |
| 3 | **P1-A** · خدمات البنك ومسجّل الأحداث (M1) | 1 | [`phase1/P1-A_SEC-4_bank-services.md`](phase1/P1-A_SEC-4_bank-services.md) |
| 4 | **P2-A** · الحاوية الدخيلة وخط الأساس للهجوم | 2 | [`phase2/P2-A_SEC-4_rogue-baseline.md`](phase2/P2-A_SEC-4_rogue-baseline.md) |
| 5 | **P2-E** · واجهة الحارس ومنطق القرار | 2 | [`phase2/P2-E_SEC-4_guard-api-decision.md`](phase2/P2-E_SEC-4_guard-api-decision.md) |
| 6 | **P3-F** · مراجعة الدمج | 3 | [`phase3/P3-F_SEC-4_integration-review.md`](phase3/P3-F_SEC-4_integration-review.md) |
| 7 | **P4-A** · الهجوم مع الحارس والتقرير | 4 | [`phase4/P4-A_SEC-4_guarded-report.md`](phase4/P4-A_SEC-4_guarded-report.md) |
| 8 | **P4-B** · محاولات كسر الحارس | 4 | [`phase4/P4-B_SEC-4_red-team.md`](phase4/P4-B_SEC-4_red-team.md) |
| 9 | **P5-A** · نص العرض وأمر `make demo` | 5 | [`phase5/P5-A_SEC-4_demo.md`](phase5/P5-A_SEC-4_demo.md) |

### SEC-1: المصدر والهوية

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-C** · الشهادات المحلية | 0 | [`phase0/P0-C_SEC-1_certs.md`](phase0/P0-C_SEC-1_certs.md) |
| 2 | **P1-C** · بوابة التوقيع بالوضع القديم | 1 | [`phase1/P1-C_SEC-1_signer-legacy.md`](phase1/P1-C_SEC-1_signer-legacy.md) |
| 3 | **P2-C** · mTLS وإثبات المصدر | 2 | [`phase2/P2-C_SEC-1_mtls-provenance.md`](phase2/P2-C_SEC-1_mtls-provenance.md) |
| 4 | **P2-D** · بوابة التوقيع بالوضع المحمي | 2 | [`phase2/P2-D_SEC-1_signer-guarded.md`](phase2/P2-D_SEC-1_signer-guarded.md) |
| 5 | **P4-F** · التوثيق | 4 | [`phase4/P4-F_SEC-1_docs.md`](phase4/P4-F_SEC-1_docs.md) |

### SEC-2: سلامة سلسلة الموافقات

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-D** · التوقيع والمفاتيح | 0 | [`phase0/P0-D_SEC-2_signing-keys.md`](phase0/P0-D_SEC-2_signing-keys.md) |
| 2 | **P1-B** · خدمة الرواتب ومراجعة الأحداث | 1 | [`phase1/P1-B_SEC-2_payroll-emitters.md`](phase1/P1-B_SEC-2_payroll-emitters.md) |
| 3 | **P2-B** · السياسات وآلة الحالات ومنع التكرار | 2 | [`phase2/P2-B_SEC-2_state-machine.md`](phase2/P2-B_SEC-2_state-machine.md) |
| 4 | **P4-F** · التوثيق | 4 | [`phase4/P4-F_SEC-1_docs.md`](phase4/P4-F_SEC-1_docs.md) |

### SEC-3: الاحتواء والتدقيق

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-E** · مخطط قاعدة البيانات | 0 | [`phase0/P0-E_SEC-3_db-schema.md`](phase0/P0-E_SEC-3_db-schema.md) |
| 2 | **P1-D** · سجل التدقيق المتسلسل | 1 | [`phase1/P1-D_SEC-3_audit-log.md`](phase1/P1-D_SEC-3_audit-log.md) |
| 3 | **P1-E** · قاطع الدائرة بالحدود الثابتة | 1 | [`phase1/P1-E_SEC-3_breaker-static.md`](phase1/P1-E_SEC-3_breaker-static.md) |
| 4 | **P2-F** · العمليات الحساسة وقائمة المراجعة وربط قاطع الدائرة | 2 | [`phase2/P2-F_SEC-3_sensitive-review.md`](phase2/P2-F_SEC-3_sensitive-review.md) |
| 5 | **P3-D** · الحدود الديناميكية للقاطع والسيناريو 7 | 3 | [`phase3/P3-D_SEC-3_breaker-dynamic.md`](phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 6 | **P4-C** · قياس الأداء بـ Locust | 4 | [`phase4/P4-C_SEC-3_bench.md`](phase4/P4-C_SEC-3_bench.md) |

### AI-1: البيانات والمحاكاة واللوحة

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-F** · البيانات الأساسية للبنك | 0 | [`phase0/P0-F_AI-1_seed-data.md`](phase0/P0-F_AI-1_seed-data.md) |
| 2 | **P1-F** · مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة | 1 | [`phase1/P1-F_AI-1_offline-generator.md`](phase1/P1-F_AI-1_offline-generator.md) |
| 3 | **P2-J** · هيكل لوحة المراقبة | 2 | [`phase2/P2-J_AI-1_dashboard-v1.md`](phase2/P2-J_AI-1_dashboard-v1.md) |
| 4 | **P3-E** · بيانات هجمات السيناريوهين 6 و9 | 3 | [`phase3/P3-E_AI-1_scenario-data.md`](phase3/P3-E_AI-1_scenario-data.md) |
| 5 | **P4-D** · إكمال لوحة المراقبة | 4 | [`phase4/P4-D_AI-1_dashboard-final.md`](phase4/P4-D_AI-1_dashboard-final.md) |
| 6 | **P5-B** · تجهيز تسجيل الفيديو الاحتياطي | 5 | [`phase5/P5-B_AI-1_video.md`](phase5/P5-B_AI-1_video.md) |

### AI-2: نموذج Markov

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-G** · عينة الأحداث اليدوية | 0 | [`phase0/P0-G_AI-2_sample-fixtures.md`](phase0/P0-G_AI-2_sample-fixtures.md) |
| 2 | **P1-G** · رموز الأحداث ونسخة Markov الأولى | 1 | [`phase1/P1-G_AI-2_markov-v1.md`](phase1/P1-G_AI-2_markov-v1.md) |
| 3 | **P2-G** · تدريب Markov على البيانات الحقيقية | 2 | [`phase2/P2-G_AI-2_markov-real.md`](phase2/P2-G_AI-2_markov-real.md) |
| 4 | **P3-A** · تسليم Markov النهائي | 3 | [`phase3/P3-A_AI-2_markov-final.md`](phase3/P3-A_AI-2_markov-final.md) |
| 5 | **P4-G** · التشغيل من الصفر على جهاز نظيف | 4 | [`phase4/P4-G_AI-2_clean-run.md`](phase4/P4-G_AI-2_clean-run.md) |

### AI-3: Isolation Forest والتقييم

| # | المهمة | المرحلة | الملف |
| --- | --- | --- | --- |
| 1 | **P0-H** · واجهة النموذج والنسخة الوهمية | 0 | [`phase0/P0-H_AI-3_anomaly-interface.md`](phase0/P0-H_AI-3_anomaly-interface.md) |
| 2 | **P1-H** · الخصائص ونسخة Isolation Forest الأولى | 1 | [`phase1/P1-H_AI-3_iforest-v1.md`](phase1/P1-H_AI-3_iforest-v1.md) |
| 3 | **P2-H** · تدريب Isolation Forest وملف الحدود الطبيعية | 2 | [`phase2/P2-H_AI-3_iforest-baselines.md`](phase2/P2-H_AI-3_iforest-baselines.md) |
| 4 | **P3-B** · الدمج وضبط العتبة والربط بالحارس | 3 | [`phase3/P3-B_AI-3_combined-thresholds.md`](phase3/P3-B_AI-3_combined-thresholds.md) |
| 5 | **P3-C** · التقييم واختبارات السيناريوهات 6 و9 و10 | 3 | [`phase3/P3-C_AI-3_eval-scenarios.md`](phase3/P3-C_AI-3_eval-scenarios.md) |
| 6 | **P4-E** · توحيد الأرقام | 4 | [`phase4/P4-E_AI-3_numbers-consistency.md`](phase4/P4-E_AI-3_numbers-consistency.md) |

## حسب المرحلة

### المرحلة 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) · البوابة G0

- **P0-A** · هيكل المستودع (M0) · SEC-4 (ثائر) → [`phase0/P0-A_SEC-4_repo-skeleton.md`](phase0/P0-A_SEC-4_repo-skeleton.md)
- **P0-B** · ملف العقود المشتركة · SEC-4 (ثائر) → [`phase0/P0-B_SEC-4_contracts.md`](phase0/P0-B_SEC-4_contracts.md)
- **P0-C** · الشهادات المحلية · SEC-1 → [`phase0/P0-C_SEC-1_certs.md`](phase0/P0-C_SEC-1_certs.md)
- **P0-D** · التوقيع والمفاتيح · SEC-2 → [`phase0/P0-D_SEC-2_signing-keys.md`](phase0/P0-D_SEC-2_signing-keys.md)
- **P0-E** · مخطط قاعدة البيانات · SEC-3 → [`phase0/P0-E_SEC-3_db-schema.md`](phase0/P0-E_SEC-3_db-schema.md)
- **P0-F** · البيانات الأساسية للبنك · AI-1 → [`phase0/P0-F_AI-1_seed-data.md`](phase0/P0-F_AI-1_seed-data.md)
- **P0-G** · عينة الأحداث اليدوية · AI-2 → [`phase0/P0-G_AI-2_sample-fixtures.md`](phase0/P0-G_AI-2_sample-fixtures.md)
- **P0-H** · واجهة النموذج والنسخة الوهمية · AI-3 → [`phase0/P0-H_AI-3_anomaly-interface.md`](phase0/P0-H_AI-3_anomaly-interface.md)

### المرحلة 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) · البوابة G1

- **P1-A** · خدمات البنك ومسجّل الأحداث (M1) · SEC-4 (ثائر) → [`phase1/P1-A_SEC-4_bank-services.md`](phase1/P1-A_SEC-4_bank-services.md)
- **P1-B** · خدمة الرواتب ومراجعة الأحداث · SEC-2 → [`phase1/P1-B_SEC-2_payroll-emitters.md`](phase1/P1-B_SEC-2_payroll-emitters.md)
- **P1-C** · بوابة التوقيع بالوضع القديم · SEC-1 → [`phase1/P1-C_SEC-1_signer-legacy.md`](phase1/P1-C_SEC-1_signer-legacy.md)
- **P1-D** · سجل التدقيق المتسلسل · SEC-3 → [`phase1/P1-D_SEC-3_audit-log.md`](phase1/P1-D_SEC-3_audit-log.md)
- **P1-E** · قاطع الدائرة بالحدود الثابتة · SEC-3 → [`phase1/P1-E_SEC-3_breaker-static.md`](phase1/P1-E_SEC-3_breaker-static.md)
- **P1-F** · مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة · AI-1 → [`phase1/P1-F_AI-1_offline-generator.md`](phase1/P1-F_AI-1_offline-generator.md)
- **P1-G** · رموز الأحداث ونسخة Markov الأولى · AI-2 → [`phase1/P1-G_AI-2_markov-v1.md`](phase1/P1-G_AI-2_markov-v1.md)
- **P1-H** · الخصائص ونسخة Isolation Forest الأولى · AI-3 → [`phase1/P1-H_AI-3_iforest-v1.md`](phase1/P1-H_AI-3_iforest-v1.md)

### المرحلة 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) · البوابة G2

- **P2-A** · الحاوية الدخيلة وخط الأساس للهجوم · SEC-4 (ثائر) → [`phase2/P2-A_SEC-4_rogue-baseline.md`](phase2/P2-A_SEC-4_rogue-baseline.md)
- **P2-B** · السياسات وآلة الحالات ومنع التكرار · SEC-2 → [`phase2/P2-B_SEC-2_state-machine.md`](phase2/P2-B_SEC-2_state-machine.md)
- **P2-C** · mTLS وإثبات المصدر · SEC-1 → [`phase2/P2-C_SEC-1_mtls-provenance.md`](phase2/P2-C_SEC-1_mtls-provenance.md)
- **P2-D** · بوابة التوقيع بالوضع المحمي · SEC-1 → [`phase2/P2-D_SEC-1_signer-guarded.md`](phase2/P2-D_SEC-1_signer-guarded.md)
- **P2-E** · واجهة الحارس ومنطق القرار · SEC-4 (ثائر) → [`phase2/P2-E_SEC-4_guard-api-decision.md`](phase2/P2-E_SEC-4_guard-api-decision.md)
- **P2-F** · العمليات الحساسة وقائمة المراجعة وربط قاطع الدائرة · SEC-3 → [`phase2/P2-F_SEC-3_sensitive-review.md`](phase2/P2-F_SEC-3_sensitive-review.md)
- **P2-G** · تدريب Markov على البيانات الحقيقية · AI-2 → [`phase2/P2-G_AI-2_markov-real.md`](phase2/P2-G_AI-2_markov-real.md)
- **P2-H** · تدريب Isolation Forest وملف الحدود الطبيعية · AI-3 → [`phase2/P2-H_AI-3_iforest-baselines.md`](phase2/P2-H_AI-3_iforest-baselines.md)
- **P2-J** · هيكل لوحة المراقبة · AI-1 → [`phase2/P2-J_AI-1_dashboard-v1.md`](phase2/P2-J_AI-1_dashboard-v1.md)

### المرحلة 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) · البوابة G3

- **P3-A** · تسليم Markov النهائي · AI-2 → [`phase3/P3-A_AI-2_markov-final.md`](phase3/P3-A_AI-2_markov-final.md)
- **P3-B** · الدمج وضبط العتبة والربط بالحارس · AI-3 → [`phase3/P3-B_AI-3_combined-thresholds.md`](phase3/P3-B_AI-3_combined-thresholds.md)
- **P3-C** · التقييم واختبارات السيناريوهات 6 و9 و10 · AI-3 → [`phase3/P3-C_AI-3_eval-scenarios.md`](phase3/P3-C_AI-3_eval-scenarios.md)
- **P3-D** · الحدود الديناميكية للقاطع والسيناريو 7 · SEC-3 → [`phase3/P3-D_SEC-3_breaker-dynamic.md`](phase3/P3-D_SEC-3_breaker-dynamic.md)
- **P3-E** · بيانات هجمات السيناريوهين 6 و9 · AI-1 → [`phase3/P3-E_AI-1_scenario-data.md`](phase3/P3-E_AI-1_scenario-data.md)
- **P3-F** · مراجعة الدمج · SEC-4 (ثائر) → [`phase3/P3-F_SEC-4_integration-review.md`](phase3/P3-F_SEC-4_integration-review.md)

### المرحلة 4: التحقق الكامل والأرقام (23 تشرين الثاني) · البوابة G4

- **P4-A** · الهجوم مع الحارس والتقرير · SEC-4 (ثائر) → [`phase4/P4-A_SEC-4_guarded-report.md`](phase4/P4-A_SEC-4_guarded-report.md)
- **P4-B** · محاولات كسر الحارس · SEC-4 (ثائر) → [`phase4/P4-B_SEC-4_red-team.md`](phase4/P4-B_SEC-4_red-team.md)
- **P4-C** · قياس الأداء بـ Locust · SEC-3 → [`phase4/P4-C_SEC-3_bench.md`](phase4/P4-C_SEC-3_bench.md)
- **P4-D** · إكمال لوحة المراقبة · AI-1 → [`phase4/P4-D_AI-1_dashboard-final.md`](phase4/P4-D_AI-1_dashboard-final.md)
- **P4-E** · توحيد الأرقام · AI-3 → [`phase4/P4-E_AI-3_numbers-consistency.md`](phase4/P4-E_AI-3_numbers-consistency.md)
- **P4-F** · التوثيق · SEC-1 وSEC-2 → [`phase4/P4-F_SEC-1_docs.md`](phase4/P4-F_SEC-1_docs.md)
- **P4-G** · التشغيل من الصفر على جهاز نظيف · AI-2 → [`phase4/P4-G_AI-2_clean-run.md`](phase4/P4-G_AI-2_clean-run.md)

### المرحلة 5: العرض (24 تشرين الثاني) · البوابة —

- **P5-A** · نص العرض وأمر `make demo` · SEC-4 (ثائر) → [`phase5/P5-A_SEC-4_demo.md`](phase5/P5-A_SEC-4_demo.md)
- **P5-B** · تجهيز تسجيل الفيديو الاحتياطي · AI-1 → [`phase5/P5-B_AI-1_video.md`](phase5/P5-B_AI-1_video.md)
