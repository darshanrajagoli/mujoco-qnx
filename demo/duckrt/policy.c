#include <math.h>
#include "policy.h"

static void dense(const float *x, int n, const float *w, const float *b, int m, float *y, int silu)
{
    for (int j = 0; j < m; j++) y[j] = b[j];
    for (int i = 0; i < n; i++) {           /* row-major w[n][m]: stream rows for cache locality */
        const float xi = x[i], *wr = w + (long)i * m;
        for (int j = 0; j < m; j++) y[j] += xi * wr[j];
    }
    if (silu) for (int j = 0; j < m; j++) y[j] = y[j] / (1.0f + expf(-y[j]));
}

void policy_infer(const float obs[POL_IN], float act[POL_OUT])
{
    float x[POL_IN], h0[POL_L0_OUT], h1[POL_L1_OUT], h2[POL_L2_OUT], o[POL_L3_OUT];
    for (int i = 0; i < POL_IN; i++) x[i] = (obs[i] - pol_mean[i]) * pol_inv[i];
    dense(x,  POL_L0_IN, pol_w0, pol_b0, POL_L0_OUT, h0, 1);
    dense(h0, POL_L1_IN, pol_w1, pol_b1, POL_L1_OUT, h1, 1);
    dense(h1, POL_L2_IN, pol_w2, pol_b2, POL_L2_OUT, h2, 1);
    dense(h2, POL_L3_IN, pol_w3, pol_b3, POL_L3_OUT, o, 0);
    for (int j = 0; j < POL_OUT; j++) act[j] = tanhf(o[j]);   /* Split -> loc half -> tanh */
}
