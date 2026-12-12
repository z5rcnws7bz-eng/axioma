# Partition signatures v1

Coordinate i is the bit with integer weight 2^i. X is uniform on all binary n-tuples and Y = F(X) for a deterministic synchronous update. A is a nonzero proper mask in increasing numerical order and B is its complement. S1(A) = I(Y_A;Y_B) uses only masks A < B. S2(A) = I(X_A;Y_B) and S3(A) = I(X_A;Y_B | X_B) use every directed mask. Lag k evaluates the same functions on (X,F^k(X)). All information is in bits.

The graph has an arc i to j if a single flip of input i ever changes output j. Loops count. Structural equivalence is directed graph isomorphism. Dynamical equivalence is arbitrary state conjugacy. Cube conjugacy uses only coordinate permutations and coordinatewise complements.
