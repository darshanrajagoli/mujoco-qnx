/* Allocation-free MLP inference for the duck walking policy.
   No heap, no locks, no syscalls: safe to call from a SCHED_FIFO thread. */
#pragma once
#include "policy_weights.h"
void policy_infer(const float obs[POL_IN], float act[POL_OUT]);
