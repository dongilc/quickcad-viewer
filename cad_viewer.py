"""
QuickCAD Viewer - 가볍고 빠른 STEP/STP/STL 3D 뷰어
Vibe Coding 경진대회 예제 프로젝트
"""
import sys
import os
import time

# OCC 백엔드를 먼저 로드해야 함
from OCC.Display.backend import load_backend
load_backend("pyqt5")

from PyQt5 import QtCore, QtGui, QtWidgets
from OCC.Display.qtDisplay import qtViewer3d
from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.STEPCAFControl import STEPCAFControl_Reader
from OCC.Core.StlAPI import StlAPI_Reader
from OCC.Core.IGESControl import IGESControl_Reader
from OCC.Core.TopoDS import TopoDS_Shape, TopoDS_Iterator
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.Quantity import Quantity_Color, Quantity_TOC_RGB, Quantity_NOC_GRAY
from OCC.Core.AIS import AIS_ViewCube
from OCC.Core.Graphic3d import Graphic3d_TransformPers, Graphic3d_TMF_TriedronPers, Graphic3d_Vec2i
from OCC.Core.Aspect import Aspect_TOTP_RIGHT_UPPER
from OCC.Core.TDocStd import TDocStd_Document
from OCC.Core.TCollection import TCollection_ExtendedString
from OCC.Core.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorSurf, XCAFDoc_ColorGen, XCAFDoc_ColorCurv
from OCC.Core.XCAFApp import XCAFApp_Application
from OCC.Core.TDF import TDF_LabelSequence, TDF_Label
from OCC.Core.TopAbs import TopAbs_FACE
from OCC.Core.TopExp import TopExp_Explorer

SUPPORTED_FORMATS = {
    ".step": "STEP",
    ".stp": "STEP",
    ".stl": "STL",
    ".iges": "IGES",
    ".igs": "IGES",
}

FILE_FILTER = "CAD Files (*.step *.stp *.stl *.iges *.igs);;STEP Files (*.step *.stp);;STL Files (*.stl);;IGES Files (*.iges *.igs);;All Files (*)"


def load_step_with_colors(filepath):
    """STEP 파일을 색상 정보 포함하여 로드 (XDE 방식)"""
    app = XCAFApp_Application.GetApplication()
    doc = TDocStd_Document(TCollection_ExtendedString("pythonocc-doc"))
    app.InitDocument(doc)

    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetNameMode(True)
    reader.SetLayerMode(True)

    status = reader.ReadFile(filepath)
    if status != IFSelect_RetDone:
        raise RuntimeError(f"STEP 파일을 읽을 수 없습니다: {filepath}")

    reader.Transfer(doc)

    shape_tool = XCAFDoc_DocumentTool.ShapeTool(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool(doc.Main())

    shapes_with_colors = []

    # 모든 최상위 형상 라벨 수집
    labels = TDF_LabelSequence()
    shape_tool.GetFreeShapes(labels)

    def _get_color(label):
        """라벨에서 색상을 찾아 반환. 없으면 None."""
        c = Quantity_Color()
        for ct in [XCAFDoc_ColorSurf, XCAFDoc_ColorGen, XCAFDoc_ColorCurv]:
            if color_tool.GetColor(label, ct, c):
                return Quantity_Color(c.Red(), c.Green(), c.Blue(), Quantity_TOC_RGB)
        return None

    def _process_label(label, depth=0):
        if depth > 50:  # 무한 재귀 방지
            return
        shape = shape_tool.GetShape(label)
        if shape is None or shape.IsNull():
            return

        color = _get_color(label)

        if shape_tool.IsAssembly(label):
            sub_labels = TDF_LabelSequence()
            shape_tool.GetComponents(label, sub_labels)
            for i in range(sub_labels.Length()):
                comp_label = sub_labels.Value(i + 1)
                ref_label = TDF_Label()
                if shape_tool.GetReferredShape(comp_label, ref_label):
                    # 컴포넌트 색상 우선, 없으면 참조 형상 색상
                    comp_color = _get_color(comp_label) or _get_color(ref_label) or color
                    ref_shape = shape_tool.GetShape(ref_label)
                    if ref_shape and not ref_shape.IsNull():
                        if shape_tool.IsAssembly(ref_label):
                            _process_label(ref_label, depth + 1)
                        else:
                            shapes_with_colors.append((ref_shape, comp_color))
                else:
                    _process_label(comp_label, depth + 1)
        else:
            shapes_with_colors.append((shape, color))

    for i in range(labels.Length()):
        _process_label(labels.Value(i + 1))

    app.Close(doc)
    return shapes_with_colors


def load_step_simple(filepath):
    """색상 없이 단순 로드 (폴백)"""
    reader = STEPControl_Reader()
    status = reader.ReadFile(filepath)
    if status != IFSelect_RetDone:
        raise RuntimeError(f"STEP 파일을 읽을 수 없습니다: {filepath}")
    reader.TransferRoots()
    return [(reader.OneShape(), None)]


def load_stl(filepath):
    reader = StlAPI_Reader()
    shape = TopoDS_Shape()
    if not reader.Read(shape, filepath):
        raise RuntimeError(f"STL 파일을 읽을 수 없습니다: {filepath}")
    return [(shape, None)]


def load_iges(filepath):
    reader = IGESControl_Reader()
    status = reader.ReadFile(filepath)
    if status != IFSelect_RetDone:
        raise RuntimeError(f"IGES 파일을 읽을 수 없습니다: {filepath}")
    reader.TransferRoots()
    return [(reader.OneShape(), None)]


def load_step_with_colors_safe(filepath):
    """별도 프로세스에서 XDE 색상 파싱을 시도. 크래시 시 None 반환."""
    import subprocess, json, tempfile

    script = f'''
import json, sys, glob
filepath = glob.glob(r"{filepath}")[0] if "*" in r"{filepath}" else r"{filepath}"
try:
    from OCC.Core.STEPCAFControl import STEPCAFControl_Reader
    from OCC.Core.TDocStd import TDocStd_Document
    from OCC.Core.TCollection import TCollection_ExtendedString
    from OCC.Core.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorSurf, XCAFDoc_ColorGen, XCAFDoc_ColorCurv
    from OCC.Core.XCAFApp import XCAFApp_Application
    from OCC.Core.TDF import TDF_LabelSequence, TDF_Label
    from OCC.Core.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCC.Core.IFSelect import IFSelect_RetDone

    app = XCAFApp_Application.GetApplication()
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    app.InitDocument(doc)
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    status = reader.ReadFile(filepath)
    if status != IFSelect_RetDone:
        print(json.dumps({{"error": "read failed"}}))
        sys.exit(1)
    reader.Transfer(doc)
    shape_tool = XCAFDoc_DocumentTool.ShapeTool(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool(doc.Main())
    labels = TDF_LabelSequence()
    shape_tool.GetFreeShapes(labels)
    results = []
    for i in range(labels.Length()):
        label = labels.Value(i + 1)
        c = Quantity_Color()
        has_color = False
        for ct in [XCAFDoc_ColorSurf, XCAFDoc_ColorGen, XCAFDoc_ColorCurv]:
            if color_tool.GetColor(label, ct, c):
                has_color = True
                break
        color = [c.Red(), c.Green(), c.Blue()] if has_color else None
        results.append(color)
    app.Close(doc)
    print(json.dumps({{"colors": results}}))
except Exception as e:
    print(json.dumps({{"error": str(e)}}))
    sys.exit(1)
'''
    try:
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8')
        tmp.write(script)
        tmp.close()
        result = subprocess.run(
            [sys.executable, tmp.name],
            capture_output=True, text=True, timeout=30
        )
        os.unlink(tmp.name)
        if result.returncode == 0:
            data = json.loads(result.stdout.strip())
            return data.get("colors")
    except Exception:
        pass
    return None


def load_cad_file(filepath):
    ext = os.path.splitext(filepath)[1].lower()
    fmt = SUPPORTED_FORMATS.get(ext)
    if fmt == "STEP":
        return load_step_simple(filepath)
    elif fmt == "STL":
        return load_stl(filepath)
    elif fmt == "IGES":
        return load_iges(filepath)
    else:
        raise RuntimeError(f"지원하지 않는 파일 형식: {ext}")


class CADViewer3d(qtViewer3d):
    """우클릭 드래그를 Pan(이동)으로 오버라이드, 뷰큐브 애니메이션 지원"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._view_cube = None
        self._anim_timer = QtCore.QTimer(self)
        self._anim_timer.setInterval(16)  # ~60fps
        self._anim_timer.timeout.connect(self._update_cube_animation)

    def set_view_cube(self, view_cube):
        self._view_cube = view_cube

    def _update_cube_animation(self):
        if self._view_cube and self._view_cube.HasAnimation():
            self._view_cube.UpdateAnimation(True)
            self._display.Context.UpdateCurrentViewer()
        else:
            self._anim_timer.stop()

    def mouseReleaseEvent(self, event):
        pt = event.pos()
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._display.Select(pt.x(), pt.y())
            # 뷰 큐브 클릭 시 애니메이션 시작
            if self._view_cube and self._view_cube.HasAnimation():
                self._anim_timer.start()
        self.cursor = "arrow"

    def mouseMoveEvent(self, evt):
        pt = evt.pos()
        buttons = evt.buttons()
        modifiers = evt.modifiers()

        # 좌클릭 드래그 = 회전
        if (
            buttons == QtCore.Qt.MouseButton.LeftButton
            and modifiers != QtCore.Qt.Modifier.SHIFT
        ):
            self.cursor = "rotate"
            self._display.Rotation(pt.x(), pt.y())
            self._drawbox = False

        # 우클릭 드래그 = 이동 (Pan)
        elif (
            buttons == QtCore.Qt.MouseButton.RightButton
            and modifiers != QtCore.Qt.Modifier.SHIFT
        ):
            dx = pt.x() - self.dragStartPosX
            dy = pt.y() - self.dragStartPosY
            self.dragStartPosX = pt.x()
            self.dragStartPosY = pt.y()
            self.cursor = "pan"
            self._display.Pan(dx, -dy)
            self._drawbox = False

        # 가운데 드래그 = 이동 (Pan)
        elif buttons == QtCore.Qt.MouseButton.MiddleButton:
            dx = pt.x() - self.dragStartPosX
            dy = pt.y() - self.dragStartPosY
            self.dragStartPosX = pt.x()
            self.dragStartPosY = pt.y()
            self.cursor = "pan"
            self._display.Pan(dx, -dy)
            self._drawbox = False

        else:
            self._drawbox = False
            self._display.MoveTo(pt.x(), pt.y())
            self.cursor = "arrow"


class CADViewerWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QuickCAD Viewer")
        self.resize(1200, 800)
        self.setAcceptDrops(True)

        # 3D 뷰어
        self.viewer = CADViewer3d(self)
        self.setCentralWidget(self.viewer)

        # 메뉴바
        self._create_menus()

        # 상태바
        self.statusBar().showMessage("파일을 열거나 드래그앤드롭 하세요  |  지원 형식: STEP, STP, STL, IGES")

        # 뷰어 초기화
        self.viewer.InitDriver()
        self.display = self.viewer._display

        # 배경 그라데이션
        self.display.set_bg_gradient_color([230, 235, 240], [160, 170, 180])

        # 축 표시
        self.display.display_triedron()

        # 뷰 큐브 추가 (우측 상단)
        self._add_view_cube()

        self.current_file = None

    def _add_view_cube(self):
        view_cube = AIS_ViewCube()
        view_cube.SetSize(65)
        view_cube.SetFontHeight(12)
        view_cube.SetTransformPersistence(
            Graphic3d_TransformPers(
                Graphic3d_TMF_TriedronPers,
                Aspect_TOTP_RIGHT_UPPER,
                Graphic3d_Vec2i(85, 85),
            )
        )
        view_cube.SetDrawAxes(True)
        view_cube.SetFixedAnimationLoop(False)
        view_cube.SetDuration(0.5)
        view_cube.SetResetCamera(True)
        view_cube.SetFitSelected(True)
        view_cube.SetAutoStartAnimation(True)
        self.display.Context.Display(view_cube, True)
        self.view_cube = view_cube
        self.viewer.set_view_cube(view_cube)

    def _create_menus(self):
        menubar = self.menuBar()

        # File 메뉴
        file_menu = menubar.addMenu("File")

        open_action = QtWidgets.QAction("Open...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file_dialog)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        exit_action = QtWidgets.QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View 메뉴
        view_menu = menubar.addMenu("View")

        fit_action = QtWidgets.QAction("Fit All", self)
        fit_action.setShortcut("F")
        fit_action.triggered.connect(self.fit_all)
        view_menu.addAction(fit_action)

        view_menu.addSeparator()

        shaded_action = QtWidgets.QAction("Shaded", self)
        shaded_action.setShortcut("S")
        shaded_action.triggered.connect(self.set_shaded)
        view_menu.addAction(shaded_action)

        wireframe_action = QtWidgets.QAction("Wireframe", self)
        wireframe_action.setShortcut("W")
        wireframe_action.triggered.connect(self.set_wireframe)
        view_menu.addAction(wireframe_action)

        self.mesh_edge_action = QtWidgets.QAction("Show Mesh Edges", self)
        self.mesh_edge_action.setShortcut("M")
        self.mesh_edge_action.setCheckable(True)
        self.mesh_edge_action.setChecked(True)
        self.mesh_edge_action.triggered.connect(self.toggle_mesh_edges)
        view_menu.addAction(self.mesh_edge_action)

        view_menu.addSeparator()

        # 뷰 방향
        top_action = QtWidgets.QAction("Top View", self)
        top_action.setShortcut("Ctrl+1")
        top_action.triggered.connect(lambda: self.display.View_Top())
        view_menu.addAction(top_action)

        front_action = QtWidgets.QAction("Front View", self)
        front_action.setShortcut("Ctrl+2")
        front_action.triggered.connect(lambda: self.display.View_Front())
        view_menu.addAction(front_action)

        right_action = QtWidgets.QAction("Right View", self)
        right_action.setShortcut("Ctrl+3")
        right_action.triggered.connect(lambda: self.display.View_Right())
        view_menu.addAction(right_action)

        iso_action = QtWidgets.QAction("Isometric View", self)
        iso_action.setShortcut("Ctrl+0")
        iso_action.triggered.connect(lambda: self.display.View_Iso())
        view_menu.addAction(iso_action)

    def open_file_dialog(self):
        filepath, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "CAD 파일 열기", "", FILE_FILTER
        )
        if filepath:
            self.load_file(filepath)

    def load_file(self, filepath):
        if not os.path.exists(filepath):
            self.statusBar().showMessage(f"파일을 찾을 수 없습니다: {filepath}")
            return

        ext = os.path.splitext(filepath)[1].lower()
        if ext not in SUPPORTED_FORMATS:
            self.statusBar().showMessage(f"지원하지 않는 형식: {ext}")
            return

        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        self.statusBar().showMessage(f"로딩 중: {os.path.basename(filepath)}...")
        QtWidgets.QApplication.processEvents()

        try:
            t0 = time.time()
            shapes_with_colors = load_cad_file(filepath)
            load_time = time.time() - t0

            self.display.EraseAll()

            # 뷰 큐브 다시 표시
            self.display.Context.Display(self.view_cube, True)

            # 색상별로 형상 표시
            ctx = self.display.Context
            for shape, color in shapes_with_colors:
                if shape is None or shape.IsNull():
                    continue
                if color is not None:
                    r, g, b = color.Red(), color.Green(), color.Blue()
                    ais_shps = self.display.DisplayShape(
                        shape,
                        color=Quantity_Color(r, g, b, Quantity_TOC_RGB),
                        update=False,
                    )
                else:
                    ais_shps = self.display.DisplayShape(shape, update=False)

                # 개별 형상: 하이라이트 비활성화 + 메쉬 에지 끄기
                if ais_shps:
                    for ais_shp in ais_shps:
                        ctx.Deactivate(ais_shp)
                        ais_shp.Attributes().SetFaceBoundaryDraw(False)

            self.display.Repaint()
            self.display.FitAll()

            self.current_file = filepath
            fname = os.path.basename(filepath)
            self.setWindowTitle(f"QuickCAD Viewer - {fname}")
            self.statusBar().showMessage(
                f"{fname}  |  {SUPPORTED_FORMATS[ext]}  |  파트 {len(shapes_with_colors)}개  |  로딩 시간: {load_time:.2f}초"
            )

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "오류", str(e))
            self.statusBar().showMessage(f"오류: {e}")

        finally:
            QtWidgets.QApplication.restoreOverrideCursor()

    def fit_all(self):
        self.display.FitAll()

    def set_shaded(self):
        self.display.SetModeShaded()
        self.statusBar().showMessage("Shaded 모드")

    def set_wireframe(self):
        self.display.SetModeWireFrame()
        self.statusBar().showMessage("Wireframe 모드")

    def toggle_mesh_edges(self):
        show = self.mesh_edge_action.isChecked()
        ctx = self.display.Context
        from OCC.Core.AIS import AIS_ListOfInteractive, AIS_ListIteratorOfListOfInteractive
        ais_list = AIS_ListOfInteractive()
        ctx.DisplayedObjects(ais_list)
        it = AIS_ListIteratorOfListOfInteractive(ais_list)
        while it.More():
            obj = it.Value()
            try:
                # 뷰 큐브는 건너뛰기
                if obj.IsKind("AIS_ViewCube"):
                    it.Next()
                    continue
                drawer = obj.Attributes()
                drawer.SetFaceBoundaryDraw(show)
                ctx.Redisplay(obj, False)
            except Exception:
                pass
            it.Next()
        ctx.UpdateCurrentViewer()
        self.statusBar().showMessage(f"Mesh Edges: {'ON' if show else 'OFF'}")

    # 드래그앤드롭
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            filepath = urls[0].toLocalFile()
            self.load_file(filepath)


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("QuickCAD Viewer")

    window = CADViewerWindow()
    window.show()
    window.raise_()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
