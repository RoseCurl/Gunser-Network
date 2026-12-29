// Package gsr: aturan token & reward GSR (logika keeper, belum di-wire ke Cosmos SDK).
package gsr

import "errors"

const (
	GSR        uint64 = 1_000_000 // ugsr
	MaxSupply         = 10_000_000 * GSR
	BaseReward        = GSR
	PerRef            = GSR / 2
	Invite            = 3 * GSR / 2
	Session    int64  = 86400
)

// Alokasi PROPOSAL, belum disahkan.
var Genesis = map[string]uint64{
	"community": 6_000_000 * GSR, "ecosystem": 1_500_000 * GSR,
	"treasury": 1_000_000 * GSR, "liquidity": 800_000 * GSR,
	"validators": 500_000 * GSR, "security": 200_000 * GSR,
}

type account struct {
	start          int64
	pending        uint64
	refs           uint64
	referrer       string
	claimed, valid bool
}

type State struct {
	Pool     uint64
	Balances map[string]uint64
	Attestor string // verifikator anti-fraud
	MaxRefs  uint64
	acc      map[string]*account
}

func New(attestor string) *State {
	return &State{Pool: Genesis["community"], Balances: map[string]uint64{}, Attestor: attestor, MaxRefs: 20, acc: map[string]*account{}}
}

func (s *State) get(a string) *account {
	if s.acc[a] == nil {
		s.acc[a] = &account{}
	}
	return s.acc[a]
}

// throttle: reward dibagi dua setiap kali sisa pool berkurang setengah.
func (s *State) throttle(amt uint64) uint64 {
	for th := Genesis["community"] / 2; th > 0 && s.Pool <= th; th /= 2 {
		amt /= 2
	}
	return min(amt, s.Pool)
}

func (s *State) pay(to string, amt uint64) {
	s.Pool -= amt
	s.Balances[to] += amt
}

func (s *State) Register(user, referrer string) error {
	u := s.get(user)
	if user == referrer || u.referrer != "" || u.start != 0 || u.claimed || s.get(referrer).referrer == user {
		return errors.New("referral ditolak")
	}
	u.referrer = referrer
	return nil
}

// Start: now harus waktu blok, bukan waktu perangkat.
func (s *State) Start(user string, now int64) error {
	u := s.get(user)
	if u.start != 0 {
		return errors.New("sesi masih aktif atau belum di-claim")
	}
	u.start = now
	u.pending = BaseReward + PerRef*min(u.refs, s.MaxRefs)
	return nil
}

func (s *State) Claim(user string, now int64) (uint64, error) {
	u := s.get(user)
	if u.start == 0 || now-u.start < Session {
		return 0, errors.New("belum bisa claim")
	}
	amt := s.throttle(u.pending)
	s.pay(user, amt)
	u.start, u.claimed = 0, true
	return amt, nil
}

// Validate: hanya attestor, setelah claim pertama.
func (s *State) Validate(sender, referee string) error {
	u := s.get(referee)
	if sender != s.Attestor || u.referrer == "" || !u.claimed || u.valid {
		return errors.New("validasi ditolak")
	}
	u.valid = true
	s.get(u.referrer).refs++
	s.pay(u.referrer, s.throttle(Invite))
	return nil
}
