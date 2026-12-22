"""MuMu capture in a disposable worker, with ADB validation and fallback."""
import atexit, ctypes as c, json, multiprocessing as mp, os, re, subprocess, time
from pathlib import Path
import cv2
import numpy as np

def index_for(serial, rows):
    ports = [int(serial.split(':')[1])] if re.fullmatch(r'127\.0\.0\.1:\d+',serial) else []
    # The emulator alias is only a candidate. Compare against its ADB image first.
    ids=[int(r['index']) for r in rows if r.get('is_android_started') and
         (int(r['adb_port']) in ports or serial=='emulator-5554' and int(r['index'])==0)]
    if len(ids)!=1:
        raise ValueError('unmapped serial')
    return ids[0]

def worker(pipe,shared,serial):
    handle=0
    try:
        root=next(Path(p) for p in (r'D:\Program Files\Netease\MuMuPlayer',r'C:\Program Files\Netease\MuMuPlayer')
                  if (Path(p)/'nx_main/sdk/external_renderer_ipc.dll').is_file())
        raw=subprocess.check_output([str(root/'nx_main/MuMuManager.exe'),'info','-v','all'],
            timeout=5,creationflags=subprocess.CREATE_NO_WINDOW)
        index=index_for(serial,json.loads(raw).values())
        dll=c.CDLL(str(root/'nx_main/sdk/external_renderer_ipc.dll'))
        I=c.c_int
        dll.nemu_connect.argtypes=[c.c_wchar_p,I]
        dll.nemu_disconnect.argtypes=[I]
        dll.nemu_disconnect.restype=None
        cap=dll.nemu_capture_display
        cap.argtypes=[I,c.c_uint,I,c.POINTER(I),c.POINTER(I),c.c_void_p]
        handle=dll.nemu_connect(str(root),index)
        if handle<=0:raise OSError('connect')
        w,y=I(),I()
        if cap(handle,0,0,c.byref(w),c.byref(y),None) or (w.value,y.value) not in ((1600,900),(1280,720),(1920,1080)):
            raise ValueError('display size')
        buf=np.empty((y.value,w.value,4),np.uint8)
        dest=np.frombuffer(shared,np.uint8).reshape(720,1280,3)
        pipe.send(index)
        while pipe.recv():
            if cap(handle,0,buf.nbytes,c.byref(w),c.byref(y),buf.ctypes.data) or (y.value,w.value)!=buf.shape[:2]:
                raise OSError('capture')
            cv2.resize(cv2.flip(cv2.cvtColor(buf,cv2.COLOR_RGBA2BGR),0),(1280,720),dst=dest)
            pipe.send(True)
    except EOFError:
        pass
    except Exception as exc:
        try:
            pipe.send(str(exc) or type(exc).__name__)
        except (EOFError, OSError):
            # The parent may already have closed the reader during shutdown.
            pass
    finally:
        if handle>0:dll.nemu_disconnect(handle)
        pipe.close()

class Reader:
    def __init__(self,serial,log):
        self.serial,self.log=serial,log
        self.proc=None
        self.retry=0
        self.previous=None
        atexit.register(self.close)

    def close(self):
        if self.proc is not None:
            self.pipe.close()
            self.proc.join(.3)
            if self.proc.is_alive():
                self.proc.terminate()
                self.proc.join(.5)
            self.proc=None

    def receive(self,timeout):
        if not self.pipe.poll(timeout):raise TimeoutError('SDK timeout')
        result=self.pipe.recv()
        if isinstance(result,str):raise OSError(result)
        return result

    def read(self,adb):
        if time.monotonic()<self.retry:return adb()
        try:
            fresh=self.proc is None
            if fresh:
                ctx=mp.get_context('spawn')
                self.pipe,child=ctx.Pipe()
                self.shared=ctx.RawArray('B',720*1280*3)
                proc=ctx.Process(target=worker,args=(child,self.shared,self.serial),daemon=True)
                proc.start()
                self.proc=proc
                child.close()
                index=self.receive(12)
                self.verify=0
                self.changed=time.monotonic()
            now=time.monotonic()
            verify=now>=self.verify or now-self.changed>3
            ref=adb() if verify else None
            self.pipe.send(True)
            if self.receive(1) is not True:raise OSError('frame')
            img=np.frombuffer(self.shared,np.uint8).reshape(720,1280,3).copy()
            small=cv2.resize(img,(96,54),interpolation=cv2.INTER_AREA)
            if small.std()<3:raise ValueError('blank frame')
            # Verify scene changes immediately, not every flicker of a badge.
            transition=self.previous is None or cv2.absdiff(self.previous,small).mean()>10
            changed=not np.array_equal(self.previous,small)
            if changed:
                self.previous=small
                self.changed=now
                # A renderer handle can silently start returning another MuMu
                # instance after it was initially verified.  Validate every
                # visual transition instead of trusting it for the full timed
                # verification window.  Otherwise a live battle on ADB can be
                # mistaken for a victory/city frame from a different instance.
                if ref is None and transition:
                    ref=adb()
                    verify=True
            if verify:
                if ref.shape!=img.shape or cv2.absdiff(ref,img).mean()>18:
                    raise ValueError('ADB image mismatch')
                self.verify=now+45
                self.changed=now
            if fresh:self.log('MuMu SDK %s · index %d · 1280x720',self.serial,index)
            return img
        except Exception as exc:
            self.close()
            self.retry=time.monotonic()+60
            self.log('MuMu SDK -> ADB · %s · %s',self.serial,exc)
            return adb()
