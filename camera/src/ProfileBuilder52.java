import java.util.*;
import java.nio.file.*;
import java.io.*;
import org.jf.dexlib2.*;
import org.jf.dexlib2.iface.*;
import org.jf.dexlib2.immutable.*;
import org.jf.dexlib2.immutable.reference.*;
import org.jf.dexlib2.immutable.instruction.*;
import org.jf.dexlib2.rewriter.*;

public class ProfileBuilder52 {
  static final String target="Lcom/mi/device/Psyche;";
  static final Map<String,String> mapping=Map.of("LAa/c;","Lcom/mi/device/psyche/internal/Initializer;", "LYf/c;","Lcom/mi/device/psyche/internal/Strings;","LYf/b;","Lcom/mi/device/psyche/internal/Cache;","LYf/b$a;","Lcom/mi/device/psyche/internal/Storage;");
  static final DexRewriter rewrite=new DexRewriter(new RewriterModule(){
    @Override public Rewriter<String> getTypeRewriter(Rewriters rw){return new TypeRewriter(){
      @Override protected String rewriteUnwrappedType(String n){return mapping.getOrDefault(n,n);}
    };}
  });
  public static void main(String[] args)throws Exception{
    String base="L"+Files.readAllLines(Path.of("eng39/profile-official.txt")).get(0).substring(5)+";";
    Set<String> keep=new HashSet<>(mapping.keySet());keep.addAll(List.of("Le2/f;","LLr/g;","LRe/a;","LRe/b;",base));
    keep.addAll(Files.readAllLines(Path.of("eng44/types.txt")));
    List<ClassDef> result=new ArrayList<>();
    Opcodes o=Opcodes.forApi(35);
    for(String dex:List.of("camera.dex","classes2.dex","classes3.dex")){
      for(ClassDef cls:DexFileFactory.loadDexFile(new File(dex),o).getClasses()){
        String id=cls.getType();
        if(!keep.remove(id) && !id.startsWith(base.substring(0,base.length()-1)+"$")&&!id.startsWith("Lcom/xiaomi/compat/camera2/")) continue;
        if(id.equals("LYf/c;")||id.equals("LAa/c;")){
          ArrayList<Method> methods=new ArrayList<>();
          for(Method m:cls.getMethods()){
            if((id.equals("LYf/c;")&&m.getName().equals("c")&&m.getParameterTypes().size()==2)||
               (id.equals("LAa/c;")&&m.getName().equals("j")&&m.getParameterTypes().size()==1))methods.add(m);
          }
          if(methods.size()!=1)throw new Exception("Unexpected class API");
          cls=new ImmutableClassDef(id,cls.getAccessFlags(),"Ljava/lang/Object;",List.of(),null,null,null,methods);
        }
        result.add(ImmutableClassDef.of(rewrite.getClassDefRewriter().rewrite(cls)));
      }
    }
    if(!keep.isEmpty())throw new Exception(keep.toString());
    var ctor=new ImmutableMethodReference(base,"<init>",List.of(),"V");
    var body=new ImmutableMethodImplementation(1,List.of(
        new ImmutableInstruction35c(Opcode.INVOKE_DIRECT,1,0,0,0,0,0,ctor),
        new ImmutableInstruction35c(Opcode.INVOKE_STATIC,0,0,0,0,0,0,new ImmutableMethodReference("Lcom/mi/device/psyche/internal/Preview52;","init",List.of(),"V")),new ImmutableInstruction10x(Opcode.RETURN_VOID)),List.of(),List.of());
    var init=new ImmutableMethod(target,"<init>",List.of(),"V",0x10001,Set.of(),Set.of(),body);
    // Use 12X role 21 directly. No SAT/telephoto or extra hardware is advertised.
    var wide = new ImmutableMethod(target,"m3",List.of(),"Z",1,Set.of(),Set.of(),new ImmutableMethodImplementation(1,List.of(
         new ImmutableInstruction11n(Opcode.CONST_4,0,1),new ImmutableInstruction11x(Opcode.RETURN,0)),List.of(),List.of()));
    var limit = new ImmutableMethod(target,"h1",List.of(),"I",1,Set.of(),Set.of(),new ImmutableMethodImplementation(1,List.of(
         new ImmutableInstruction21s(Opcode.CONST_16,0,4096),new ImmutableInstruction11x(Opcode.RETURN,0)),List.of(),List.of()));
    for(ClassDef cl:result)if(cl.getType().equals(base))for(Method m:cl.getMethods()){
      if((m.getName().equals("m3")||m.getName().equals("h1")) && (m.getAccessFlags()&0x10)!=0) throw new Exception("final "+m.getName());
    }
    String javaHelper="Lcom/mi/device/psyche/internal/Frame49;";
    var selector=new ImmutableMethod(target,"W0",List.of(),"I",1,Set.of(),Set.of(),new ImmutableMethodImplementation(1,List.of(
         new ImmutableInstruction11n(Opcode.CONST_4,0,3),new ImmutableInstruction11x(Opcode.RETURN,0)),List.of(),List.of()));
    var levels=new ImmutableMethod(target,"T0",List.of(),"Landroid/util/SparseArray;",1,Set.of(),Set.of(),new ImmutableMethodImplementation(1,List.of(
         new ImmutableInstruction35c(Opcode.INVOKE_STATIC,0,0,0,0,0,0,new ImmutableMethodReference(javaHelper,"zoom",List.of(),"Landroid/util/SparseArray;")),
         new ImmutableInstruction11x(Opcode.MOVE_RESULT_OBJECT,0),new ImmutableInstruction11x(Opcode.RETURN_OBJECT,0)),List.of(),List.of()));
    var model=new ImmutableMethod(target,"c",List.of(),"Landroid/util/SparseArray;",1,Set.of(),Set.of(),new ImmutableMethodImplementation(1,List.of(
         new ImmutableInstruction35c(Opcode.INVOKE_STATIC,0,0,0,0,0,0,new ImmutableMethodReference(javaHelper,"model",List.of(),"Landroid/util/SparseArray;")),
         new ImmutableInstruction11x(Opcode.MOVE_RESULT_OBJECT,0),new ImmutableInstruction11x(Opcode.RETURN_OBJECT,0)),List.of(),List.of()));
    result.add(new ImmutableClassDef(target,1,base,List.of(),"Psyche.java",Set.of(),List.of(),List.of(init,wide,limit,selector,levels,model)));
    final String helper="Lcom/mi/device/psyche/internal/Lens52;";
    int added=0;
    for(String dex:List.of("camera.dex","classes2.dex","classes5.dex"))for(ClassDef cl:DexFileFactory.loadDexFile(new File(dex),o).getClasses()){
      String id=cl.getType();
      if(!Set.of("Lzi/a;","Lrs/b;","Lcom/xiaomi/cam/watermark/WatermarkRemover$b;").contains(id))continue;
      ArrayList<Method> methods=new ArrayList<>();
      for(Method m:cl.getMethods()){
        var impl=m.getImplementation();
        if(impl==null){methods.add(m);continue;}
        var code=new org.jf.dexlib2.builder.MutableMethodImplementation(impl);
        boolean changed=false;
        if(id.equals("Lzi/a;")&&m.getName().equals("<init>")&&m.getParameterTypes().size()==2){
          if(impl.getRegisterCount()!=5)throw new AssertionError();
          int i=0;while(code.getInstructions().get(i).getOpcode()!=Opcode.RETURN_VOID)i++;
          code.addInstruction(i,new org.jf.dexlib2.builder.instruction.BuilderInstruction35c(Opcode.INVOKE_STATIC,1,2,0,0,0,0,new ImmutableMethodReference(helper,"bind",List.of("Ljava/lang/Object;"),"V")));
          changed=true;added++;
        }else if(id.contains("WatermarkRemover")){
          for(int i=0;i<code.getInstructions().size();i++){
            var ins=code.getInstructions().get(i);
            if(ins instanceof org.jf.dexlib2.iface.instruction.formats.Instruction35c ref && ref.getReference() instanceof org.jf.dexlib2.iface.reference.MethodReference fn && fn.getDefiningClass().equals("Lxv/l;")){
              String name=switch(fn.getName()){case "c"->"eq";case "g"->"require";default->throw new Exception(fn.getName());};
              code.replaceInstruction(i,new org.jf.dexlib2.builder.instruction.BuilderInstruction35c(Opcode.INVOKE_STATIC,2,ref.getRegisterC(),ref.getRegisterD(),0,0,0,new ImmutableMethodReference(helper,name,fn.getParameterTypes(),fn.getReturnType())));
              changed=true;
            }
          }
        }
        methods.add(changed?new ImmutableMethod(id,m.getName(),m.getParameters(),m.getReturnType(),m.getAccessFlags(),m.getAnnotations(),m.getHiddenApiRestrictions(),code):m);
      }
      result.add(new ImmutableClassDef(id,cl.getAccessFlags(),cl.getSuperclass(),cl.getInterfaces(),cl.getSourceFile(),cl.getAnnotations(),cl.getFields(),methods));
      added++;
    }
    if(added!=4)throw new AssertionError(added);

    int edits=0;
    for(String dex:List.of("classes5.dex","classes10.dex"))for(ClassDef cl:DexFileFactory.loadDexFile(new File(dex),o).getClasses()){
      String id=cl.getType();
      if(!Set.of("LVh/e;","Lxp/a;","Lxp/a$a;","Lxp/a$b;","Lxp/a$c;","Lxp/b;","Lxp/c;","Lxp/d;").contains(id))continue;
      ArrayList<Method> methods=new ArrayList<>();
      for(Method m:cl.getMethods()){
        String nm=m.getName();
        if(id.equals("Lxp/a;") && (nm.equals("capacity")||nm.equals("duplicateBuffer"))){
          var impl=m.getImplementation();
          if(impl.getRegisterCount()!=1)throw new AssertionError("regs");
          List<org.jf.dexlib2.iface.instruction.Instruction> code=new ArrayList<>();
          code.add(new ImmutableInstruction35c(Opcode.INVOKE_STATIC,1,0,0,0,0,0,new ImmutableMethodReference(nm.equals("capacity")?"LSh/Link50;":"Lcom/mi/device/psyche/internal/Lens52;",nm.equals("capacity")?"size":"apply",List.of("Lxp/a;"),"V")));
          for(var ins:impl.getInstructions())code.add(ins);
          methods.add(new ImmutableMethod(id,nm,m.getParameters(),m.getReturnType(),m.getAccessFlags(),m.getAnnotations(),m.getHiddenApiRestrictions(),new ImmutableMethodImplementation(1,code,impl.getTryBlocks(),List.of())));
          edits++;
        }else if(id.equals("Lxp/a;") && nm.equals("release")){
          var impl=m.getImplementation();
          List<org.jf.dexlib2.iface.instruction.Instruction> code=new ArrayList<>();
          for(var ins:impl.getInstructions()){
            if(ins instanceof org.jf.dexlib2.iface.instruction.ReferenceInstruction ref && ref.getReference() instanceof org.jf.dexlib2.iface.reference.MethodReference fn && fn.getDefiningClass().equals("Ld/m;")&&fn.getName().equals("b")){
              code.add(new ImmutableInstruction35c(Opcode.INVOKE_INTERFACE,1,2,0,0,0,0,new ImmutableMethodReference("Ljava/lang/ref/Cleaner$Cleanable;","clean",List.of(),"V")));edits++;
            }else code.add(ins);
          }
          methods.add(new ImmutableMethod(id,nm,m.getParameters(),m.getReturnType(),m.getAccessFlags(),m.getAnnotations(),m.getHiddenApiRestrictions(),new ImmutableMethodImplementation(impl.getRegisterCount(),code,impl.getTryBlocks(),impl.getDebugItems())));
        }else methods.add(m);
      }
      result.add(new ImmutableClassDef(id,cl.getAccessFlags(),cl.getSuperclass(),cl.getInterfaces(),cl.getSourceFile(),cl.getAnnotations(),cl.getFields(),methods));
    }
    if(edits!=3)throw new AssertionError(edits);

    result.addAll(DexFileFactory.loadDexFile(new File("eng52/meta.dex"),o).getClasses());
    DexFileFactory.writeDexFile("eng52/profile.dex",new ImmutableDexFile(o,result));
    System.out.println("classes: "+result.size());
  }
}
// SPDX-License-Identifier: Apache-2.0
