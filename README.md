# MITSAI IAM

A focused IAM console on top of Zitadel: create users without an invitation
email, assign roles, register internal applications, and show each app how to
check the Zitadel role claim. Super Admin sees every section; Admin Sekolah is
limited to Dashboard, Pengguna, Jawatan, and Tetapan.

```bash
npm run start
npm run db:upgrade
npm run dev
```

- Web: http://localhost:3000
- API: http://localhost:8000
- API docs: http://localhost:8000/docs

See `master-plan.md` and `AGENTS.md` for the architecture and invariants.
