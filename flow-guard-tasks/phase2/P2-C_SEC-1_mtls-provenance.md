# P2-C · mTLS وإثبات المصدر

| | |
| --- | --- |
| **العضو المسؤول** | SEC-1 |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec1/provenance` |
| **يعتمد على** | P0-C. ابدأ فوراً، فالمنطق كله قابل للاختبار بنسخة وهمية من المُصدِّق. أما اختبار السيناريو 1 الكامل فيحتاج واجهة الحارس التي يبنيها SEC-4 بالتوازي |

---

## 1. قبل أن تبدأ

- [ ] **P0-C** · الشهادات المحلية (SEC-1) مدمجة في `main`. الملف: `phase0/P0-C_SEC-1_certs.md`
- [ ] ملاحظة: P0-C. ابدأ فوراً، فالمنطق كله قابل للاختبار بنسخة وهمية من المُصدِّق. أما اختبار السيناريو 1 الكامل فيحتاج واجهة الحارس التي يبنيها SEC-4 بالتوازي
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec1/provenance
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-C: mTLS وإثبات المصدر`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

## 3. البرومبت

```text
You are working on "Flow Guard" (حارس تسلسل العمليات), a hackathon prototype: an independent
guard service in front of a bank signing gateway that only allows signing when the payment
went through every approval step in order, comes from a trusted service running an approved
image, is within velocity limits, and does not look anomalous.

Before doing anything, read these files fully:
- docs/SPEC.md          (full technical specification — the source of truth)
- docs/CONTRACTS.md     (frozen interfaces between teams — never change them)
- docs/TEAM_TASKS.md    (who owns which file)

Rules:
1. Only create or modify the files listed under "Files you own" in my task. If you need a change
   in a file owned by someone else, STOP and tell me exactly what change is needed instead of
   making it. You may read any file.
2. Never change docs/CONTRACTS.md. If the contract seems wrong, stop and explain why.
3. Python 3.11, type hints everywhere, pydantic v2, small pure functions for rules, ruff clean.
4. Every random process takes --seed (default 42) and is deterministic.
5. Never commit secrets: keys and certs go to infra/secrets/ (gitignored).
6. Every new reason code gets Arabic and English text in guard/reasons.py — if you don't own that
   file, list the codes you need in your final summary.
7. Write tests together with the code. Tests must not require Docker unless marked
   @pytest.mark.integration.
8. First reply with a short plan (files, functions, tests) and wait for my "go".
   After implementing: run `ruff check . && ruff format --check .` and the tests listed under
   "Verify", fix failures, then give me a summary with: files changed, how to run, what is
   left, and any request for other team members.
9. Commit in small logical commits. Message format: "<area>: <what>". Do not push to main.

---
MY TASK:

Task (SEC-1, files you own: infra/nginx/guard.conf, infra/nginx/signer.conf, guard/attestor.py,
guard/provenance.py, scripts/pin_images.py, docker-compose.yml entries for guard_nginx,
signer_nginx, docker-proxy, tests/unit/test_provenance.py, tests/scenarios/test_01_rogue_container.py):

1. nginx (guard.conf): listen 443 ssl; ssl_verify_client on; ssl_client_certificate ca.crt;
   proxy to guard:8000 on network guard_internal; set X-Client-CN from $ssl_client_s_dn parsed
   to the CN (use a map), X-Real-IP $remote_addr; strip any incoming X-Client-CN header.
   The guard container is attached ONLY to guard_internal. Same for signer.conf in front of
   signer_gateway.
2. docker-proxy: tecnativa/docker-socket-proxy with CONTAINERS=1 and everything else 0,
   /var/run/docker.sock mounted read-only, only reachable from guard_internal.
3. guard/attestor.py: image_for_ip(ip) -> image_id | None via GET /containers/json on the proxy,
   matching NetworkSettings.Networks.*.IPAddress; 10 s cache; on any error return None
   (fail-closed). Note: nginx sees the client's bank_net IP, so the attestor must look up the
   bank_net address — document this.
4. guard/provenance.py: trusted(cn, ip, op_type, policy, lock, attestor) -> Result(ok, reasons):
   UNTRUSTED_SOURCE if cn unknown, image unknown or not pinned for that cn, or attestor returns
   None; OP_NOT_ALLOWED if op_type not in allowed_ops. Pure logic, attestor injected.
5. scripts/pin_images.py: after `docker compose build`, writes guard/trusted_images.lock.json
   {service_id: [image_id]} for bank services only; never includes the rogue image; prints a diff
   versus the previous lock.
6. Add PROVENANCE_IMAGE_CHECK=off support for unit tests only (refuse if ENV=production).

Tests: unit tests with a fake attestor for every branch; scenario 01 (integration): rogue container
with the stolen payments_svc cert calls the guard -> first request BLOCK with UNTRUSTED_SOURCE;
request without client cert rejected by nginx (HTTP 400); stopping docker-proxy -> BLOCK.

Verify: make setup && python scripts/pin_images.py && pytest tests/unit/test_provenance.py
        pytest -m "integration and scenario" -k 01
```

## 4. التحقق (تشغّله أنت)

```bash
make setup && python scripts/pin_images.py && pytest tests/unit/test_provenance.py
        pytest -m "integration and scenario" -k 01
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-D** · بوابة التوقيع بالوضع المحمي (SEC-1)
- **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر))

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
