# The import library of Vulkan's loader

`vulkan-1.lib` tells the linker which functions `vulkan-1.dll` has. It holds no code. It was made from the list of names in `vulkan-1.def`, so no SDK is needed:

```sh
llvm-dlltool -m i386:x86-64 -d vulkan-1.def -l vulkan-1.lib
```

The names are those that the loader of version 1.4.357 exports. The loader itself comes with the graphics driver.
