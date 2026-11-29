window.__ModuleLoader__.load({
  id: 'one-tone-dsh-theme',
  factory: () => ({
    inject: ['theme'],
    apply(ctx) {
      const tokens = globalThis.__ONE_TONE_DSH_PALETTE__
      if (tokens && typeof ctx.theme.overrideTokens === 'function') {
        ctx.effect(() => ctx.theme.overrideTokens('one-tone-dsh-theme', tokens))
      }
    },
  }),
})
