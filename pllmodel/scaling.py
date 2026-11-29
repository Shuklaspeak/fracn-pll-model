"""
Loop scaling: change the loop (bandwidth, capacitor area, divider ratio, VCO gain)
while keeping the phase margin, by recomputing R and Icp.

Why this file exists: in drills, the procedure was right but the *direction* of the
last substitution (R or Icp) kept flipping. The tests in tests/test_scaling.py
check the direction for you — if you get it backwards, a test fails.

THE PROCEDURE (from the 11-27 drill)
  1. PM fixed  ->  b = 1 + C1/C2 fixed  ->  C1 and C2 scale TOGETHER (by cap_factor)
                                         ->  fc must stay at sqrt(wz * wp3)
  2. fc moves by fc_factor  ->  wz and wp3 must move by fc_factor too
  3. Solve one at a time:
       wz = 1 / (R * C1)                        ->  gives R's factor
       K  = Icp * Kvco / (2*pi*N*(C1 + C2))     ->  and K = wc**2 / sqrt(b)
                                                ->  gives Icp's factor
  Rule of thumb: to hold an RC product fixed, R moves OPPOSITE to C.
"""


def scale_loop(R, C1, C2, Icp, fc_factor=1.0, cap_factor=1.0,
               N_factor=1.0, kvco_factor=1.0):
    """
    Return the new (R, C1, C2, Icp) that keep the phase margin unchanged.

    Inputs (all factors are multipliers, 1.0 = unchanged):
      fc_factor   : new fc / old fc        (e.g. 0.5 = halve the bandwidth)
      cap_factor  : new C / old C, applied to BOTH C1 and C2 (keeps b fixed)
      N_factor    : new N / old N          (e.g. 2.0 = 6 GHz -> 12 GHz output)
      kvco_factor : new Kvco / old Kvco    (e.g. 0.7 = slow corner)

    Returns
    -------
    (R_new, C1_new, C2_new, Icp_new)
    """
    C1_new = C1 * cap_factor
    C2_new = C2 * cap_factor

    # ------------------------------------------------------------------
    # YOUR PHYSICS: two lines. Replace each None with an expression using
    # fc_factor, cap_factor, N_factor, kvco_factor (only the ones that matter).
    #
    # r_factor:   wz = 1/(R*C1) must become fc_factor * wz,
    #             while C1 becomes cap_factor * C1.  Solve for R_new / R.
    #
    # icp_factor: K must become fc_factor**2 * K   (K = wc^2 / sqrt(b), b fixed),
    #             while K = Icp*Kvco / (2*pi*N*(C1+C2)) and N, Kvco, C all change.
    #             Solve for Icp_new / Icp.
    #
    # Python reminders:  powers are  **  (not ^);   x**2  means x squared.
    # ------------------------------------------------------------------
    r_factor = 1 / (cap_factor * fc_factor)      # <-- your formula here
    icp_factor = ((fc_factor)**2 / kvco_factor) * N_factor * cap_factor    # <-- your formula here

    if r_factor is None or icp_factor is None:
        raise NotImplementedError("scale_loop: fill in r_factor and icp_factor")

    R_new = R * r_factor
    Icp_new = Icp * icp_factor
    return R_new, C1_new, C2_new, Icp_new
