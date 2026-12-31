# Material for the Zensical team

This branch holds test material for Zensical 0.1.8. It is not part of the site.
The site generator is in `legoleze/web/` on the `main` branch.

- `reproduction.zip`: a project from `zensical new` with 63,500 empty files in
  `docs/`. `zensical build` prints `Build started` and never ends. The README
  in the zip has the steps.
- `patches/stall.patch`: a proposed fix for that stall, against Zensical v0.1.8.
- `patches/0001` to `0004` and `patches/zrx-0005`: patches that lower the build
  memory on a large site. `0001` is a variant of `stall.patch`. `zrx-0005` is
  against zrx commit 60793b5.

AI agents wrote the patches and ran the tests. The patches are not signed off.
Use them as you like, or only as notes.
