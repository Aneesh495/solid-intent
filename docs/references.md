# Sources and scope

The geometry, training phrases, request corpus and bench plan are original to Solid Intent. The synthetic files are distributed under the project MIT license. The upstream packages retain their own licenses. The wheel includes no upstream mesh library binaries. Install dependencies from the lockfile.

- [3MF Core](https://github.com/3MFConsortium/spec_core/tree/997b385e06f3181cf9aae0c578e0b45ccd48ccb2) defines the model package and units. [lib3mf](https://pypi.org/project/lib3mf/2.5.0/) independently reads its build items.
- [CGAL polygon mesh processing](https://github.com/CGAL/cgal/tree/28811b671a12b5caa9e3688569dadbc6b3728fe6/Polygon_mesh_processing) informs the distinction between topological and geometric checks. [OpenSCAD](https://github.com/openscad/openscad/tree/41f58fe57c03457a3a8b4dc541ef5654ec3e8c78) provides a reference for constructive modeling. Neither is a runtime dependency.
- [PrusaSlicer 2.9.8](https://github.com/prusa3d/PrusaSlicer/tree/9d6d12461f0ac466fa3f923a266a6ba818ef464a) supplies independent digital previews. The [bench guide](bench.md) specifies the verified disk image and flags.
- [Trimesh](https://pypi.org/project/trimesh/4.12.2/) reads STL. [Shapely](https://pypi.org/project/shapely/2.1.2/) supplies polygon operations and constrained triangulation. NumPy and SciPy support triangle math and connected components. [The lockfile](../uv.lock) pins distributions and hashes.

## Boundaries

[Facet](https://github.com/Aneesh495/facet/blob/e36a2e8fbbf95cafeae06ed4bed645b4ef4fd49c/README.md) operates on solids. [Kerf](https://github.com/Aneesh495/kerf/blob/2b09cd10fbf80db16404e0f7334fd863d1e51d90/README.md) computes toolpaths. [Caliper](https://github.com/Aneesh495/caliper/blob/c7061a403ed4f969236a2cb2d07ad0e16edc7919/README.md) inspects measured surfaces. Solid Intent owns the input grammar, fit constraints, editable specification and checks from the original request through the exported mesh.
