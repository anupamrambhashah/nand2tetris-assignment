
// ======================================
// NAND2TETRIS CAPSTONE - BOX DRAWING
// K = 64
// Width = 16 pixels
// Height = 20 rows
// Starting row = 64
// ======================================

(START)

// Check keyboard
@KBD
D=M
@DRAW
D;JNE

@CLEAR
0;JMP


// ======================================
// DRAW BLACK BOX
// ======================================

(DRAW)

@SCREEN
D=A
@2048
D=D+A

@R13
M=D

@20
D=A
@R14
M=D

(DRAW_LOOP)

@R13
A=M
M=-1

@32
D=A
@R13
M=D+M

@R14
MD=M-1

@DRAW_LOOP
D;JGT

@START
0;JMP


// ======================================
// CLEAR BOX
// ======================================

(CLEAR)

@SCREEN
D=A
@2048
D=D+A

@R13
M=D

@20
D=A
@R14
M=D

(CLEAR_LOOP)

@R13
A=M
M=0

@32
D=A
@R13
M=D+M

@R14
MD=M-1

@CLEAR_LOOP
D;JGT

@START
0;JMP
