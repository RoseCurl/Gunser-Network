package gsr

import "testing"

func TestSupplyCap(t *testing.T) {
	var sum uint64
	for _, v := range Genesis {
		sum += v
	}
	if sum != MaxSupply {
		t.Fatal(sum)
	}
}

func TestMiningAndReferral(t *testing.T) {
	s := New("att")
	if s.Register("a", "a") == nil {
		t.Fatal("self referral")
	}
	_ = s.Register("b", "a")
	_ = s.Start("b", 1)
	if s.Start("b", 2) == nil {
		t.Fatal("sesi ganda")
	}
	if _, err := s.Claim("b", Session); err == nil {
		t.Fatal("claim terlalu cepat")
	}
	if v, _ := s.Claim("b", Session+1); v != GSR {
		t.Fatal(v)
	}
	if _, err := s.Claim("b", Session*3); err == nil {
		t.Fatal("claim ganda")
	}
	if s.Validate("x", "b") != nil && s.Validate("att", "b") != nil {
		t.Fatal("validasi gagal")
	}
	if s.Validate("att", "b") == nil || s.Balances["a"] != Invite {
		t.Fatal("bonus ganda/salah")
	}
	_ = s.Start("a", 10)
	if v, _ := s.Claim("a", 10+Session); v != GSR+PerRef {
		t.Fatal(v)
	}
}

func TestCapAndEmptyPool(t *testing.T) {
	s := New("att")
	s.get("a").refs = 999
	_ = s.Start("a", 1)
	if v, _ := s.Claim("a", 1+Session); v != 11*GSR {
		t.Fatal(v)
	}
	s.Pool = 5
	_ = s.Start("a", 2)
	if v, _ := s.Claim("a", 2+Session); v > 5 || s.Pool > 5 {
		t.Fatal("pool jebol")
	}
}

func TestHalving(t *testing.T) {
	for pool, want := range map[uint64]uint64{6_000_000 * GSR: GSR, 3_000_000 * GSR: GSR / 2, 1_500_000 * GSR: GSR / 4} {
		s := New("att")
		s.Pool = pool
		_ = s.Start("a", 1)
		if v, _ := s.Claim("a", 1+Session); v != want {
			t.Fatal(pool, v)
		}
	}
}
