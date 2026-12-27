! Read layers from standard input and print the gas fraction that SOCRATES uses on the axis of a table.
! Line 1: number of gases, layers, position of water (0 = no water), logical l_mixing_ratio, position of the gas with the axis.
! Line 2: identifiers of the gases. Then 1 line of mass mixing ratios for each layer.
PROGRAM gas_fraction
  USE realtype_rd, ONLY: RealK
  USE inter_pt_lookup_mod, ONLY: inter_pt_lookup
  IMPLICIT NONE
  INTEGER :: n_gas, n_layer, i_water, i_axis, i
  LOGICAL :: l_mixing_ratio
  INTEGER, ALLOCATABLE :: type_absorb(:), index_sb(:)
  LOGICAL, ALLOCATABLE :: l_self(:)
  REAL(RealK), ALLOCATABLE, DIMENSION(:,:) :: p, t, f00, f01, f10, f11
  REAL(RealK), ALLOCATABLE, DIMENSION(:,:,:) :: q, fgf
  INTEGER, ALLOCATABLE, DIMENSION(:,:) :: jp, jt, jtt
  INTEGER, ALLOCATABLE, DIMENSION(:,:,:) :: jgf, jgfp1
  REAL(RealK) :: p_table(2), t_table(2,2)
  REAL(RealK) :: axis(3) = [0.0_RealK, 0.1_RealK, 1.0_RealK]

  READ(*,*) n_gas, n_layer, i_water, l_mixing_ratio, i_axis
  ALLOCATE(type_absorb(n_gas), index_sb(n_gas), l_self(n_gas), q(1,n_layer,n_gas))
  ALLOCATE(p(1,n_layer), t(1,n_layer), f00(1,n_layer), f01(1,n_layer), f10(1,n_layer), f11(1,n_layer))
  ALLOCATE(jp(1,n_layer), jt(1,n_layer), jtt(1,n_layer))
  ALLOCATE(fgf(1,n_layer,1), jgf(1,n_layer,1), jgfp1(1,n_layer,1))
  READ(*,*) type_absorb
  DO i=1, n_layer
    READ(*,*) q(1,i,:)
  END DO
  l_self = .FALSE.; l_self(i_axis) = .TRUE.
  index_sb = 0;     index_sb(i_axis) = 1
  p = 1.0E+05_RealK
  t = 1000.0_RealK
  p_table = LOG([1.0E+04_RealK, 1.0E+06_RealK])
  t_table(1,:) = 500.0_RealK
  t_table(2,:) = 1500.0_RealK
  CALL inter_pt_lookup(1, n_layer, 2, 2, 3, n_gas, 1, 1, n_layer, 3, n_gas, &
    type_absorb, l_self, index_sb, i_water > 0, l_mixing_ratio, MAX(i_water, 1), &
    p, t, q, p_table, t_table, axis, &
    f00, f01, f10, f11, jp, jt, jtt, fgf, jgf, jgfp1)
  DO i=1, n_layer
    PRINT '(F12.9)', fgf(1,i,1)*axis(jgf(1,i,1)) + (1.0_RealK - fgf(1,i,1))*axis(jgfp1(1,i,1))
  END DO
END PROGRAM gas_fraction
