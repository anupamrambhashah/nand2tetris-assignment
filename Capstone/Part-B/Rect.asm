
 // Computes the area of a rectangle
 // RAM[0] contains the rectangle height
 // RAM[1] contains the rectangle width
 // Result is stored in RAM[2]

 @R0
 D=M

 @counter
 M=D

 @R1
 D=M

 @R2
 M=0

 (LOOP)
 @counter
 D=M

 @END
 D;JEQ

 @R1
 D=M

 @R2
 M=D+M

 @counter
 M=M-1

 @LOOP
 0;JMP

 (END)
 @END
 0;JMP
