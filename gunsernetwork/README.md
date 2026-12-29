# GunserNetwork — Tahap 1 (fondasi, BUKAN testnet aktif)
## Menjalankan
- Tes logika: `cd chain && go test ./...` (Go 1.22+)
- Dashboard: buka `web/index.html`
## Arsitektur target
Android/Web/Desktop -> node Cosmos SDK + CometBFT (saldo, mining, referral)
Backend Go + PostgreSQL: akun, OAuth, 2FA, anti-fraud (attestor). Tidak menyimpan kunci.
## Status
Ada: aturan supply/reward + tes, logo SVG utama, dashboard simulasi (ID/EN, terang/gelap).
Belum: chain Cosmos SDK (modul, pesan, genesis, validator), wallet, backend, database, keamanan/Security Circle,
Next.js, Android, desktop, explorer, admin, leaderboard, variasi logo, Docker, CI, dokumen keamanan, deployment.
## Urutan berikutnya
1. Scaffold chain (Ignite CLI), pindahkan gsr.go ke keeper x/distribution, state on-chain
2. Wallet  3. Backend + DB  4. Web + explorer  5. Android  6. Desktop + admin

## Tahap 2: persiapan testnet
- Halving: reward turun 1/2 tiap sisa community pool berkurang setengah.
- `./scripts/scaffold.sh` membuat chain Cosmos SDK (belum pernah dijalankan; sintaks Ignite bisa berbeda antarversi).
- Pesan hasil scaffold masih KOSONG: logika `chain/x/gsr` belum disambungkan ke keeper.
- Mint inflasi diset 0. Sebelum mainnet, izin mint juga harus dikunci agar governance tidak bisa menambah supply.
