! Absorption of a pair of gases from the records of a HITRAN CIA file, by 2 internal procedures of corr_k_single.f90.
! Input, line 1: number of temperatures and wavenumbers. Line 2: limits of the band [m-1]. Line 3: temperatures [K].
! Line 4: wavenumbers [m-1]. Output: number of records in the band, then 1 line of coefficients for each temperature.
! The molar masses and the atomic mass are 1, so a coefficient is 1e-10 times the number in the file.
PROGRAM pair_lookup
  USE realtype_rd, ONLY: RealK
  USE def_hitran_record
  IMPLICIT NONE
  INTERFACE
    SUBROUTINE map_heap_func(arr, map)
      USE realtype_rd, ONLY: RealK
      REAL(RealK), INTENT(IN) :: arr(:)
      INTEGER, INTENT(OUT) :: map(:)
    END SUBROUTINE map_heap_func
  END INTERFACE
  TYPE(StrCIARec), ALLOCATABLE :: cia(:)
  INTEGER :: i, j, ipt, n_t, n_nu, num_cia_lines_in_band, iu_cia, iu_monitor
  INTEGER :: ib = 1, ibb = 1, i_gas_1 = 1, i_gas_2 = 1
  REAL(RealK) :: band_min(1), band_max(1), lower_band_limit, upper_band_limit
  REAL(RealK) :: molar_weight(1) = 1.0_RealK, atomic_mass_unit = 1.0_RealK
  REAL(RealK), ALLOCATABLE :: t_calc(:), nu_wgt(:), kabs(:)

  READ(*,*) n_t, n_nu
  ALLOCATE(t_calc(n_t), nu_wgt(n_nu), kabs(n_nu))
  READ(*,*) band_min, band_max
  READ(*,*) t_calc
  READ(*,*) nu_wgt
  OPEN(NEWUNIT=iu_cia, FILE='pair.cia', ACTION='READ')
  OPEN(NEWUNIT=iu_monitor, STATUS='SCRATCH')
  CALL access_cia_int
  PRINT '(A,I0)', 'records ', num_cia_lines_in_band
  IF (num_cia_lines_in_band == 0) STOP
  DO ipt=1, n_t
    CALL calc_cia_abs_int
    PRINT '(A,*(1X,ES23.16))', 'row', kabs
  END DO

CONTAINS
  INCLUDE 'procedures.inc'
END PROGRAM pair_lookup
