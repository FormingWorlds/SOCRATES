! Read a number n and n values from standard input, for each list until the end; print the map that map_heap_func gives.
PROGRAM sort_map
  USE realtype_rd, ONLY: RealK
  IMPLICIT NONE
  INTERFACE
    SUBROUTINE map_heap_func(arr, map)
      USE realtype_rd, ONLY: RealK
      REAL(RealK), INTENT(IN) :: arr(:)
      INTEGER, INTENT(OUT) :: map(:)
    END SUBROUTINE map_heap_func
  END INTERFACE
  INTEGER :: n, status
  REAL(RealK), ALLOCATABLE :: values(:)
  INTEGER, ALLOCATABLE :: map(:)

  DO
    READ(*,*,IOSTAT=status) n
    IF (status /= 0) EXIT
    ALLOCATE(values(n), map(n))
    IF (n > 0) READ(*,*) values
    CALL map_heap_func(values, map)
    PRINT '(*(I0,1X))', n, map
    DEALLOCATE(values, map)
  END DO
END PROGRAM sort_map
