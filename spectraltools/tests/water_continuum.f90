! Read an MT_CKD table (start, step, number of points; coefficients; exponents), a temperature and wavenumbers [m-1]
! from standard input, and print the self continuum of SOCRATES [m5 kg-2].
PROGRAM water_continuum
  USE realtype_rd, ONLY: RealK
  USE ckd_extern_data, ONLY: c_self_h2o_296
  USE h2o_continuum, ONLY: self_continuum
  IMPLICIT NONE
  INTEGER :: n, i
  REAL(RealK) :: t
  REAL(RealK), ALLOCATABLE :: nu(:), k(:)
  READ(*,*) c_self_h2o_296%table_start, c_self_h2o_296%table_inc, c_self_h2o_296%n_freq
  ALLOCATE(c_self_h2o_296%c(c_self_h2o_296%n_freq), c_self_h2o_296%texp(c_self_h2o_296%n_freq))
  READ(*,*) c_self_h2o_296%c
  READ(*,*) c_self_h2o_296%texp
  READ(*,*) t, n
  ALLOCATE(nu(n), k(n))
  READ(*,*) nu
  CALL self_continuum(t, 1.0E+05_RealK, 1.0E+05_RealK, n, nu, .TRUE., k)
  DO i=1, n
    PRINT '(ES24.15E3)', k(i)
  END DO
END PROGRAM water_continuum

! hitran_cnst.f90 names these 2 routines, but the continuum does not call them.
SUBROUTINE get_free_unit()
  STOP 1
END SUBROUTINE get_free_unit
SUBROUTINE open_file_in()
  STOP 1
END SUBROUTINE open_file_in
