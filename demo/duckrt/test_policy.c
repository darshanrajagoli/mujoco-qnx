/* Reads N x POL_IN float32 obs from stdin, writes N x POL_OUT actions to stdout. */
#include <stdio.h>
#include "policy.h"
int main(void){ float o[POL_IN], a[POL_OUT];
  while (fread(o, sizeof o, 1, stdin) == 1) { policy_infer(o, a); fwrite(a, sizeof a, 1, stdout); } return 0; }
