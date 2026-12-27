extends RefCounted
# Mundo <-> mapa (LOTE056, EXPERIMENTAL). Só geometria: sem nós, sem Core e sem câmera. O mundo está em metros do Core (x, y);
# o mapa, em pixels do controle que o desenha. `heading` é o rumo que fica para cima, em radianos, na mesma convenção do giro da
# câmera (0: norte no topo, ou seja, o y menor do Core). Quem escolhe o rumo é quem usa: uma câmera em primeira pessoa futura só
# precisa informar o seu.

var size := Vector2.ONE            # pixels do mapa
var center := Vector2.ZERO         # ponto do mundo no meio do mapa
var scale := 1.0                   # pixels por metro
var heading := 0.0

func to_map(world: Vector2) -> Vector2:
	return size / 2.0 + (world - center).rotated(heading) * scale

func to_world(pixel: Vector2) -> Vector2:
	return center + ((pixel - size / 2.0) / scale).rotated(-heading)

# A mesma conta de to_map, para desenhar uma imagem medida em metros.
func transform() -> Transform2D:
	return Transform2D(heading, Vector2(scale, scale), 0.0, to_map(Vector2.ZERO))
