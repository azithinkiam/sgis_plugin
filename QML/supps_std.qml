<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.18.2-Zürich" styleCategories="AllStyleCategories" hasScaleBasedVisibilityFlag="0" simplifyLocal="1" simplifyAlgorithm="0" labelsEnabled="1" simplifyDrawingTol="1" minScale="100000000" readOnly="0" maxScale="0" simplifyMaxScale="1" simplifyDrawingHints="1">
  <flags>
    <Identifiable>1</Identifiable>
    <Removable>1</Removable>
    <Searchable>1</Searchable>
    <Private>0</Private>
  </flags>
  <temporal durationField="" fixedDuration="0" enabled="0" endField="" startField="" durationUnit="min" endExpression="" mode="0" startExpression="" accumulate="0">
    <fixedRange>
      <start></start>
      <end></end>
    </fixedRange>
  </temporal>
  <renderer-v2 enableorderby="0" type="categorizedSymbol" symbollevels="0" forceraster="0" attr="IF(&quot;job_no&quot; LIKE '1323%' OR &quot;job_no&quot; LIKE '0225%',LEFT(&quot;job_no&quot;,4),&quot;supp_type&quot;)">
    <categories>
      <category label="1323 (McConnell &amp; Associates)" symbol="0" value="1323" render="true"/>
      <category label="225 (L.L. Brown &amp; Associates)" symbol="1" value="0225" render="true"/>
      <category label="Plat           (K)" symbol="2" value="K" render="true"/>
      <category label="Map          (M)" symbol="3" value="M" render="true"/>
      <category label="Historic     (H)" symbol="4" value="H" render="false"/>
      <category label="Doc           (D)" symbol="5" value="D" render="true"/>
      <category label="Raster         (R)" symbol="6" value="R" render="true"/>
      <category label="Tax Map     (T)" symbol="7" value="T" render="true"/>
      <category label="Quad         (Q)" symbol="8" value="Q" render="true"/>
      <category label="Bathy          (B)" symbol="9" value="B" render="true"/>
      <category label="Non_Plat  (P)" symbol="10" value="P" render="true"/>
      <category label="F (F)" symbol="11" value="F" render="true"/>
      <category label="Other         (O)" symbol="12" value="O" render="true"/>
      <category label="No Type Set!" symbol="13" value="" render="true"/>
    </categories>
    <symbols>
      <symbol name="0" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="255,255,78,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="255,255,78,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="1" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="78,229,255,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="78,229,255,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="10" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="255,255,191,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="255,255,191,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="11" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="78,20,255,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="78,20,255,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="12" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="254,215,144,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="254,215,144,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="13" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="255,1,9,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="35,35,35,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="255,1,9,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="35,35,35,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="2" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="150,202,38,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="150,202,38,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="3" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="253,174,97,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="253,174,97,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="4" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="139,193,156,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="139,193,156,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="5" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="24,212,215,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="24,212,215,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="6" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="171,221,164,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="171,221,164,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="7" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="107,176,175,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="107,176,175,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="8" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="213,238,178,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="213,238,178,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
      <symbol name="9" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="139,195,173,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="35,35,35,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="139,195,173,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="35,35,35,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
    </symbols>
    <source-symbol>
      <symbol name="0" alpha="1" type="fill" force_rhr="0" clip_to_extent="1">
        <data_defined_properties>
          <Option type="Map">
            <Option name="name" value="" type="QString"/>
            <Option name="properties"/>
            <Option name="type" value="collection" type="QString"/>
          </Option>
        </data_defined_properties>
        <layer enabled="1" locked="0" pass="0" class="SimpleFill">
          <Option type="Map">
            <Option name="border_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="color" value="78,229,255,255" type="QString"/>
            <Option name="joinstyle" value="bevel" type="QString"/>
            <Option name="offset" value="0,0" type="QString"/>
            <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            <Option name="offset_unit" value="MM" type="QString"/>
            <Option name="outline_color" value="78,229,255,255" type="QString"/>
            <Option name="outline_style" value="solid" type="QString"/>
            <Option name="outline_width" value="0.26" type="QString"/>
            <Option name="outline_width_unit" value="MM" type="QString"/>
            <Option name="style" value="solid" type="QString"/>
          </Option>
          <prop v="3x:0,0,0,0,0,0" k="border_width_map_unit_scale"/>
          <prop v="78,229,255,255" k="color"/>
          <prop v="bevel" k="joinstyle"/>
          <prop v="0,0" k="offset"/>
          <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
          <prop v="MM" k="offset_unit"/>
          <prop v="78,229,255,255" k="outline_color"/>
          <prop v="solid" k="outline_style"/>
          <prop v="0.26" k="outline_width"/>
          <prop v="MM" k="outline_width_unit"/>
          <prop v="solid" k="style"/>
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>
    </source-symbol>
    <colorramp name="[source]" type="gradient">
      <Option type="Map">
        <Option name="color1" value="24,212,215,255" type="QString"/>
        <Option name="color2" value="43,131,186,255" type="QString"/>
        <Option name="discrete" value="0" type="QString"/>
        <Option name="rampType" value="gradient" type="QString"/>
        <Option name="stops" value="0.25;253,174,97,255:0.5;255,255,191,255:0.75;171,221,164,255" type="QString"/>
      </Option>
      <prop v="24,212,215,255" k="color1"/>
      <prop v="43,131,186,255" k="color2"/>
      <prop v="0" k="discrete"/>
      <prop v="gradient" k="rampType"/>
      <prop v="0.25;253,174,97,255:0.5;255,255,191,255:0.75;171,221,164,255" k="stops"/>
    </colorramp>
    <rotation/>
    <sizescale/>
  </renderer-v2>
  <labeling type="rule-based">
    <rules key="{b02901b9-6838-4de6-a8ff-41b96c0f2e96}">
      <rule filter=" &quot;objectType&quot; = 'road' or&#xd;&#xa;  &quot;objectType&quot; = 'utility' or&#xd;&#xa;   &quot;objectType&quot; = 'easement' " description="Line Labels" scalemindenom="1" scalemaxdenom="7500" key="{58526f4e-8a4c-41a0-8643-f04b74e23605}">
        <settings calloutType="simple">
          <text-style fontItalic="0" previewBkgrdColor="0,0,0,255" fontSizeMapUnitScale="3x:0,0,0,0,0,0" fontSize="8.25" fontFamily="MS Shell Dlg 2" blendMode="0" textColor="255,161,9,255" namedStyle="Regular" fontLetterSpacing="0" allowHtml="0" isExpression="0" fontSizeUnit="Point" fontWordSpacing="0" textOpacity="1" fieldName="job_no" textOrientation="horizontal" multilineHeight="1" useSubstitutions="0" fontWeight="50" capitalization="0" fontUnderline="0" fontKerning="1" fontStrikeout="0">
            <text-buffer bufferOpacity="1" bufferSizeMapUnitScale="3x:0,0,0,0,0,0" bufferNoFill="0" bufferSizeUnits="MM" bufferColor="89,89,89,255" bufferJoinStyle="128" bufferSize="1" bufferDraw="1" bufferBlendMode="0"/>
            <text-mask maskType="0" maskSize="0" maskEnabled="0" maskSizeMapUnitScale="3x:0,0,0,0,0,0" maskOpacity="1" maskJoinStyle="128" maskSizeUnits="MM" maskedSymbolLayers=""/>
            <background shapeOpacity="1" shapeRadiiY="0" shapeSizeType="0" shapeDraw="0" shapeRadiiX="0" shapeBorderWidth="0" shapeOffsetY="0" shapeOffsetUnit="MM" shapeSizeY="0" shapeBlendMode="0" shapeRadiiMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthUnit="MM" shapeRotationType="0" shapeBorderColor="128,128,128,255" shapeRadiiUnit="MM" shapeOffsetMapUnitScale="3x:0,0,0,0,0,0" shapeRotation="0" shapeSizeUnit="MM" shapeSVGFile="" shapeFillColor="255,255,255,255" shapeSizeX="0" shapeOffsetX="0" shapeType="0" shapeSizeMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthMapUnitScale="3x:0,0,0,0,0,0" shapeJoinStyle="64"/>
            <shadow shadowRadiusUnit="MM" shadowRadiusAlphaOnly="0" shadowOffsetGlobal="1" shadowRadius="1.5" shadowBlendMode="6" shadowDraw="0" shadowOffsetMapUnitScale="3x:0,0,0,0,0,0" shadowColor="0,0,0,255" shadowOffsetAngle="135" shadowOffsetDist="1" shadowUnder="0" shadowOpacity="0.7" shadowOffsetUnit="MM" shadowRadiusMapUnitScale="3x:0,0,0,0,0,0" shadowScale="100"/>
            <dd_properties>
              <Option type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
            </dd_properties>
            <substitutions/>
          </text-style>
          <text-format leftDirectionSymbol="&lt;" multilineAlign="4294967295" wrapChar="" addDirectionSymbol="0" plussign="0" useMaxLineLengthForAutoWrap="1" placeDirectionSymbol="0" formatNumbers="0" decimals="3" reverseDirectionSymbol="0" autoWrapLength="0" rightDirectionSymbol=">"/>
          <placement overrunDistanceMapUnitScale="3x:0,0,0,0,0,0" layerType="UnknownGeometry" placement="2" overrunDistanceUnit="MM" geometryGeneratorType="PointGeometry" centroidWhole="0" distMapUnitScale="3x:0,0,0,0,0,0" fitInPolygonOnly="0" geometryGeneratorEnabled="0" placementFlags="1" priority="5" dist="2" lineAnchorType="0" labelOffsetMapUnitScale="3x:0,0,0,0,0,0" offsetType="0" distUnits="Point" maxCurvedCharAngleIn="25" offsetUnits="MapUnit" lineAnchorPercent="0.5" repeatDistanceUnits="Point" geometryGenerator="" preserveRotation="1" repeatDistanceMapUnitScale="3x:0,0,0,0,0,0" repeatDistance="0" centroidInside="1" overrunDistance="0" yOffset="0" polygonPlacementFlags="2" predefinedPositionOrder="TR,TL,BR,BL,R,L,TSR,BSR" quadOffset="4" xOffset="0" maxCurvedCharAngleOut="-25" rotationAngle="0"/>
          <rendering upsidedownLabels="0" mergeLines="0" maxNumLabels="500" obstacle="1" displayAll="0" fontLimitPixelSize="0" zIndex="0" scaleMax="10000000" limitNumLabels="1" minFeatureSize="5" fontMinPixelSize="3" scaleVisibility="0" drawLabels="1" obstacleFactor="1" fontMaxPixelSize="10000" scaleMin="1" obstacleType="0" labelPerPart="0"/>
          <dd_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </dd_properties>
          <callout type="simple">
            <Option type="Map">
              <Option name="anchorPoint" value="pole_of_inaccessibility" type="QString"/>
              <Option name="ddProperties" type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
              <Option name="drawToAllParts" value="false" type="bool"/>
              <Option name="enabled" value="0" type="QString"/>
              <Option name="labelAnchorPoint" value="point_on_exterior" type="QString"/>
              <Option name="lineSymbol" value="&lt;symbol name=&quot;symbol&quot; alpha=&quot;1&quot; type=&quot;line&quot; force_rhr=&quot;0&quot; clip_to_extent=&quot;1&quot;>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;layer enabled=&quot;1&quot; locked=&quot;0&quot; pass=&quot;0&quot; class=&quot;SimpleLine&quot;>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;align_dash_pattern&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;capstyle&quot; value=&quot;square&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash&quot; value=&quot;5;2&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;draw_inside_polygon&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;joinstyle&quot; value=&quot;bevel&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_color&quot; value=&quot;60,60,60,255&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_style&quot; value=&quot;solid&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width&quot; value=&quot;0.3&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;ring_filter&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;tweak_dash_pattern_on_corners&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;use_custom_dash&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;width_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;prop v=&quot;0&quot; k=&quot;align_dash_pattern&quot;/>&lt;prop v=&quot;square&quot; k=&quot;capstyle&quot;/>&lt;prop v=&quot;5;2&quot; k=&quot;customdash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;customdash_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;customdash_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;dash_pattern_offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;dash_pattern_offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;dash_pattern_offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;draw_inside_polygon&quot;/>&lt;prop v=&quot;bevel&quot; k=&quot;joinstyle&quot;/>&lt;prop v=&quot;60,60,60,255&quot; k=&quot;line_color&quot;/>&lt;prop v=&quot;solid&quot; k=&quot;line_style&quot;/>&lt;prop v=&quot;0.3&quot; k=&quot;line_width&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;line_width_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;ring_filter&quot;/>&lt;prop v=&quot;0&quot; k=&quot;tweak_dash_pattern_on_corners&quot;/>&lt;prop v=&quot;0&quot; k=&quot;use_custom_dash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;width_map_unit_scale&quot;/>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;/layer>&lt;/symbol>" type="QString"/>
              <Option name="minLength" value="0" type="double"/>
              <Option name="minLengthMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="minLengthUnit" value="MM" type="QString"/>
              <Option name="offsetFromAnchor" value="0" type="double"/>
              <Option name="offsetFromAnchorMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromAnchorUnit" value="MM" type="QString"/>
              <Option name="offsetFromLabel" value="0" type="double"/>
              <Option name="offsetFromLabelMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromLabelUnit" value="MM" type="QString"/>
            </Option>
          </callout>
        </settings>
      </rule>
      <rule filter="&quot;job_no&quot; LIKE '1323%'" description="Polygon labels" scalemindenom="1" scalemaxdenom="7500" key="{50861f4b-5bc1-4274-9ed3-754019d49fdf}">
        <settings calloutType="simple">
          <text-style fontItalic="0" previewBkgrdColor="0,0,0,255" fontSizeMapUnitScale="3x:0,0,0,0,0,0" fontSize="8.25" fontFamily="MS Shell Dlg 2" blendMode="0" textColor="0,241,255,255" namedStyle="Regular" fontLetterSpacing="0" allowHtml="0" isExpression="1" fontSizeUnit="Point" fontWordSpacing="0" textOpacity="1" fieldName="job_no || ' (' || rev_no || ')'" textOrientation="horizontal" multilineHeight="1" useSubstitutions="0" fontWeight="50" capitalization="0" fontUnderline="0" fontKerning="1" fontStrikeout="0">
            <text-buffer bufferOpacity="1" bufferSizeMapUnitScale="3x:0,0,0,0,0,0" bufferNoFill="0" bufferSizeUnits="MM" bufferColor="89,89,89,255" bufferJoinStyle="128" bufferSize="1" bufferDraw="1" bufferBlendMode="0"/>
            <text-mask maskType="0" maskSize="0" maskEnabled="0" maskSizeMapUnitScale="3x:0,0,0,0,0,0" maskOpacity="1" maskJoinStyle="128" maskSizeUnits="MM" maskedSymbolLayers=""/>
            <background shapeOpacity="1" shapeRadiiY="0" shapeSizeType="0" shapeDraw="0" shapeRadiiX="0" shapeBorderWidth="0" shapeOffsetY="0" shapeOffsetUnit="MM" shapeSizeY="0" shapeBlendMode="0" shapeRadiiMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthUnit="MM" shapeRotationType="0" shapeBorderColor="128,128,128,255" shapeRadiiUnit="MM" shapeOffsetMapUnitScale="3x:0,0,0,0,0,0" shapeRotation="0" shapeSizeUnit="MM" shapeSVGFile="" shapeFillColor="255,255,255,255" shapeSizeX="0" shapeOffsetX="0" shapeType="0" shapeSizeMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthMapUnitScale="3x:0,0,0,0,0,0" shapeJoinStyle="64">
              <symbol name="markerSymbol" alpha="0" type="marker" force_rhr="0" clip_to_extent="1">
                <data_defined_properties>
                  <Option type="Map">
                    <Option name="name" value="" type="QString"/>
                    <Option name="properties"/>
                    <Option name="type" value="collection" type="QString"/>
                  </Option>
                </data_defined_properties>
                <layer enabled="1" locked="0" pass="0" class="SimpleMarker">
                  <Option type="Map">
                    <Option name="angle" value="0" type="QString"/>
                    <Option name="color" value="255,158,23,255" type="QString"/>
                    <Option name="horizontal_anchor_point" value="1" type="QString"/>
                    <Option name="joinstyle" value="bevel" type="QString"/>
                    <Option name="name" value="circle" type="QString"/>
                    <Option name="offset" value="0,0" type="QString"/>
                    <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
                    <Option name="offset_unit" value="MM" type="QString"/>
                    <Option name="outline_color" value="35,35,35,255" type="QString"/>
                    <Option name="outline_style" value="solid" type="QString"/>
                    <Option name="outline_width" value="0" type="QString"/>
                    <Option name="outline_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
                    <Option name="outline_width_unit" value="MM" type="QString"/>
                    <Option name="scale_method" value="diameter" type="QString"/>
                    <Option name="size" value="2" type="QString"/>
                    <Option name="size_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
                    <Option name="size_unit" value="MM" type="QString"/>
                    <Option name="vertical_anchor_point" value="1" type="QString"/>
                  </Option>
                  <prop v="0" k="angle"/>
                  <prop v="255,158,23,255" k="color"/>
                  <prop v="1" k="horizontal_anchor_point"/>
                  <prop v="bevel" k="joinstyle"/>
                  <prop v="circle" k="name"/>
                  <prop v="0,0" k="offset"/>
                  <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
                  <prop v="MM" k="offset_unit"/>
                  <prop v="35,35,35,255" k="outline_color"/>
                  <prop v="solid" k="outline_style"/>
                  <prop v="0" k="outline_width"/>
                  <prop v="3x:0,0,0,0,0,0" k="outline_width_map_unit_scale"/>
                  <prop v="MM" k="outline_width_unit"/>
                  <prop v="diameter" k="scale_method"/>
                  <prop v="2" k="size"/>
                  <prop v="3x:0,0,0,0,0,0" k="size_map_unit_scale"/>
                  <prop v="MM" k="size_unit"/>
                  <prop v="1" k="vertical_anchor_point"/>
                  <data_defined_properties>
                    <Option type="Map">
                      <Option name="name" value="" type="QString"/>
                      <Option name="properties"/>
                      <Option name="type" value="collection" type="QString"/>
                    </Option>
                  </data_defined_properties>
                </layer>
              </symbol>
            </background>
            <shadow shadowRadiusUnit="MM" shadowRadiusAlphaOnly="0" shadowOffsetGlobal="1" shadowRadius="1.5" shadowBlendMode="6" shadowDraw="0" shadowOffsetMapUnitScale="3x:0,0,0,0,0,0" shadowColor="0,0,0,255" shadowOffsetAngle="135" shadowOffsetDist="1" shadowUnder="0" shadowOpacity="0.7" shadowOffsetUnit="MM" shadowRadiusMapUnitScale="3x:0,0,0,0,0,0" shadowScale="100"/>
            <dd_properties>
              <Option type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
            </dd_properties>
            <substitutions/>
          </text-style>
          <text-format leftDirectionSymbol="&lt;" multilineAlign="1" wrapChar="" addDirectionSymbol="0" plussign="0" useMaxLineLengthForAutoWrap="1" placeDirectionSymbol="0" formatNumbers="0" decimals="3" reverseDirectionSymbol="0" autoWrapLength="0" rightDirectionSymbol=">"/>
          <placement overrunDistanceMapUnitScale="3x:0,0,0,0,0,0" layerType="PolygonGeometry" placement="0" overrunDistanceUnit="MM" geometryGeneratorType="PointGeometry" centroidWhole="0" distMapUnitScale="3x:0,0,0,0,0,0" fitInPolygonOnly="0" geometryGeneratorEnabled="0" placementFlags="10" priority="5" dist="6" lineAnchorType="0" labelOffsetMapUnitScale="3x:0,0,0,0,0,0" offsetType="0" distUnits="MM" maxCurvedCharAngleIn="25" offsetUnits="MapUnit" lineAnchorPercent="0.5" repeatDistanceUnits="MM" geometryGenerator="" preserveRotation="1" repeatDistanceMapUnitScale="3x:0,0,0,0,0,0" repeatDistance="0" centroidInside="1" overrunDistance="0" yOffset="0" polygonPlacementFlags="2" predefinedPositionOrder="TR,TL,BR,BL,R,L,TSR,BSR" quadOffset="4" xOffset="0" maxCurvedCharAngleOut="-25" rotationAngle="0"/>
          <rendering upsidedownLabels="0" mergeLines="0" maxNumLabels="2000" obstacle="1" displayAll="1" fontLimitPixelSize="0" zIndex="0" scaleMax="10000000" limitNumLabels="0" minFeatureSize="0" fontMinPixelSize="3" scaleVisibility="0" drawLabels="1" obstacleFactor="1" fontMaxPixelSize="10000" scaleMin="1" obstacleType="0" labelPerPart="0"/>
          <dd_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </dd_properties>
          <callout type="simple">
            <Option type="Map">
              <Option name="anchorPoint" value="pole_of_inaccessibility" type="QString"/>
              <Option name="ddProperties" type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
              <Option name="drawToAllParts" value="false" type="bool"/>
              <Option name="enabled" value="0" type="QString"/>
              <Option name="labelAnchorPoint" value="point_on_exterior" type="QString"/>
              <Option name="lineSymbol" value="&lt;symbol name=&quot;symbol&quot; alpha=&quot;1&quot; type=&quot;line&quot; force_rhr=&quot;0&quot; clip_to_extent=&quot;1&quot;>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;layer enabled=&quot;1&quot; locked=&quot;0&quot; pass=&quot;0&quot; class=&quot;SimpleLine&quot;>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;align_dash_pattern&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;capstyle&quot; value=&quot;square&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash&quot; value=&quot;5;2&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;draw_inside_polygon&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;joinstyle&quot; value=&quot;bevel&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_color&quot; value=&quot;60,60,60,255&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_style&quot; value=&quot;solid&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width&quot; value=&quot;0.3&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;ring_filter&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;tweak_dash_pattern_on_corners&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;use_custom_dash&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;width_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;prop v=&quot;0&quot; k=&quot;align_dash_pattern&quot;/>&lt;prop v=&quot;square&quot; k=&quot;capstyle&quot;/>&lt;prop v=&quot;5;2&quot; k=&quot;customdash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;customdash_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;customdash_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;dash_pattern_offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;dash_pattern_offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;dash_pattern_offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;draw_inside_polygon&quot;/>&lt;prop v=&quot;bevel&quot; k=&quot;joinstyle&quot;/>&lt;prop v=&quot;60,60,60,255&quot; k=&quot;line_color&quot;/>&lt;prop v=&quot;solid&quot; k=&quot;line_style&quot;/>&lt;prop v=&quot;0.3&quot; k=&quot;line_width&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;line_width_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;ring_filter&quot;/>&lt;prop v=&quot;0&quot; k=&quot;tweak_dash_pattern_on_corners&quot;/>&lt;prop v=&quot;0&quot; k=&quot;use_custom_dash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;width_map_unit_scale&quot;/>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;/layer>&lt;/symbol>" type="QString"/>
              <Option name="minLength" value="0" type="double"/>
              <Option name="minLengthMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="minLengthUnit" value="MM" type="QString"/>
              <Option name="offsetFromAnchor" value="0" type="double"/>
              <Option name="offsetFromAnchorMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromAnchorUnit" value="MM" type="QString"/>
              <Option name="offsetFromLabel" value="0" type="double"/>
              <Option name="offsetFromLabelMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromLabelUnit" value="MM" type="QString"/>
            </Option>
          </callout>
        </settings>
      </rule>
      <rule filter="&quot;job_no&quot; LIKE '0225%'" description="Polygon labels" scalemindenom="1" scalemaxdenom="7500" key="{c8d4d229-980c-4779-b5eb-252a30925b59}">
        <settings calloutType="simple">
          <text-style fontItalic="0" previewBkgrdColor="0,0,0,255" fontSizeMapUnitScale="3x:0,0,0,0,0,0" fontSize="8.25" fontFamily="MS Shell Dlg 2" blendMode="0" textColor="0,241,179,255" namedStyle="Regular" fontLetterSpacing="0" allowHtml="0" isExpression="1" fontSizeUnit="Point" fontWordSpacing="0" textOpacity="1" fieldName="job_no || ' (' || rev_no || ')'" textOrientation="horizontal" multilineHeight="1" useSubstitutions="0" fontWeight="50" capitalization="0" fontUnderline="0" fontKerning="1" fontStrikeout="0">
            <text-buffer bufferOpacity="1" bufferSizeMapUnitScale="3x:0,0,0,0,0,0" bufferNoFill="0" bufferSizeUnits="MM" bufferColor="89,89,89,255" bufferJoinStyle="128" bufferSize="1" bufferDraw="1" bufferBlendMode="0"/>
            <text-mask maskType="0" maskSize="0" maskEnabled="0" maskSizeMapUnitScale="3x:0,0,0,0,0,0" maskOpacity="1" maskJoinStyle="128" maskSizeUnits="MM" maskedSymbolLayers=""/>
            <background shapeOpacity="1" shapeRadiiY="0" shapeSizeType="0" shapeDraw="0" shapeRadiiX="0" shapeBorderWidth="0" shapeOffsetY="0" shapeOffsetUnit="MM" shapeSizeY="0" shapeBlendMode="0" shapeRadiiMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthUnit="MM" shapeRotationType="0" shapeBorderColor="128,128,128,255" shapeRadiiUnit="MM" shapeOffsetMapUnitScale="3x:0,0,0,0,0,0" shapeRotation="0" shapeSizeUnit="MM" shapeSVGFile="" shapeFillColor="255,255,255,255" shapeSizeX="0" shapeOffsetX="0" shapeType="0" shapeSizeMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthMapUnitScale="3x:0,0,0,0,0,0" shapeJoinStyle="64">
              <symbol name="markerSymbol" alpha="0" type="marker" force_rhr="0" clip_to_extent="1">
                <data_defined_properties>
                  <Option type="Map">
                    <Option name="name" value="" type="QString"/>
                    <Option name="properties"/>
                    <Option name="type" value="collection" type="QString"/>
                  </Option>
                </data_defined_properties>
                <layer enabled="1" locked="0" pass="0" class="SimpleMarker">
                  <Option type="Map">
                    <Option name="angle" value="0" type="QString"/>
                    <Option name="color" value="255,158,23,255" type="QString"/>
                    <Option name="horizontal_anchor_point" value="1" type="QString"/>
                    <Option name="joinstyle" value="bevel" type="QString"/>
                    <Option name="name" value="circle" type="QString"/>
                    <Option name="offset" value="0,0" type="QString"/>
                    <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
                    <Option name="offset_unit" value="MM" type="QString"/>
                    <Option name="outline_color" value="35,35,35,255" type="QString"/>
                    <Option name="outline_style" value="solid" type="QString"/>
                    <Option name="outline_width" value="0" type="QString"/>
                    <Option name="outline_width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
                    <Option name="outline_width_unit" value="MM" type="QString"/>
                    <Option name="scale_method" value="diameter" type="QString"/>
                    <Option name="size" value="2" type="QString"/>
                    <Option name="size_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
                    <Option name="size_unit" value="MM" type="QString"/>
                    <Option name="vertical_anchor_point" value="1" type="QString"/>
                  </Option>
                  <prop v="0" k="angle"/>
                  <prop v="255,158,23,255" k="color"/>
                  <prop v="1" k="horizontal_anchor_point"/>
                  <prop v="bevel" k="joinstyle"/>
                  <prop v="circle" k="name"/>
                  <prop v="0,0" k="offset"/>
                  <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
                  <prop v="MM" k="offset_unit"/>
                  <prop v="35,35,35,255" k="outline_color"/>
                  <prop v="solid" k="outline_style"/>
                  <prop v="0" k="outline_width"/>
                  <prop v="3x:0,0,0,0,0,0" k="outline_width_map_unit_scale"/>
                  <prop v="MM" k="outline_width_unit"/>
                  <prop v="diameter" k="scale_method"/>
                  <prop v="2" k="size"/>
                  <prop v="3x:0,0,0,0,0,0" k="size_map_unit_scale"/>
                  <prop v="MM" k="size_unit"/>
                  <prop v="1" k="vertical_anchor_point"/>
                  <data_defined_properties>
                    <Option type="Map">
                      <Option name="name" value="" type="QString"/>
                      <Option name="properties"/>
                      <Option name="type" value="collection" type="QString"/>
                    </Option>
                  </data_defined_properties>
                </layer>
              </symbol>
            </background>
            <shadow shadowRadiusUnit="MM" shadowRadiusAlphaOnly="0" shadowOffsetGlobal="1" shadowRadius="1.5" shadowBlendMode="6" shadowDraw="0" shadowOffsetMapUnitScale="3x:0,0,0,0,0,0" shadowColor="0,0,0,255" shadowOffsetAngle="135" shadowOffsetDist="1" shadowUnder="0" shadowOpacity="0.7" shadowOffsetUnit="MM" shadowRadiusMapUnitScale="3x:0,0,0,0,0,0" shadowScale="100"/>
            <dd_properties>
              <Option type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
            </dd_properties>
            <substitutions/>
          </text-style>
          <text-format leftDirectionSymbol="&lt;" multilineAlign="1" wrapChar="" addDirectionSymbol="0" plussign="0" useMaxLineLengthForAutoWrap="1" placeDirectionSymbol="0" formatNumbers="0" decimals="3" reverseDirectionSymbol="0" autoWrapLength="0" rightDirectionSymbol=">"/>
          <placement overrunDistanceMapUnitScale="3x:0,0,0,0,0,0" layerType="PolygonGeometry" placement="0" overrunDistanceUnit="MM" geometryGeneratorType="PointGeometry" centroidWhole="0" distMapUnitScale="3x:0,0,0,0,0,0" fitInPolygonOnly="0" geometryGeneratorEnabled="0" placementFlags="10" priority="5" dist="6" lineAnchorType="0" labelOffsetMapUnitScale="3x:0,0,0,0,0,0" offsetType="0" distUnits="MM" maxCurvedCharAngleIn="25" offsetUnits="MapUnit" lineAnchorPercent="0.5" repeatDistanceUnits="MM" geometryGenerator="" preserveRotation="1" repeatDistanceMapUnitScale="3x:0,0,0,0,0,0" repeatDistance="0" centroidInside="1" overrunDistance="0" yOffset="0" polygonPlacementFlags="2" predefinedPositionOrder="TR,TL,BR,BL,R,L,TSR,BSR" quadOffset="4" xOffset="0" maxCurvedCharAngleOut="-25" rotationAngle="0"/>
          <rendering upsidedownLabels="0" mergeLines="0" maxNumLabels="2000" obstacle="1" displayAll="1" fontLimitPixelSize="0" zIndex="0" scaleMax="10000000" limitNumLabels="0" minFeatureSize="0" fontMinPixelSize="3" scaleVisibility="0" drawLabels="1" obstacleFactor="1" fontMaxPixelSize="10000" scaleMin="1" obstacleType="0" labelPerPart="0"/>
          <dd_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </dd_properties>
          <callout type="simple">
            <Option type="Map">
              <Option name="anchorPoint" value="pole_of_inaccessibility" type="QString"/>
              <Option name="ddProperties" type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
              <Option name="drawToAllParts" value="false" type="bool"/>
              <Option name="enabled" value="0" type="QString"/>
              <Option name="labelAnchorPoint" value="point_on_exterior" type="QString"/>
              <Option name="lineSymbol" value="&lt;symbol name=&quot;symbol&quot; alpha=&quot;1&quot; type=&quot;line&quot; force_rhr=&quot;0&quot; clip_to_extent=&quot;1&quot;>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;layer enabled=&quot;1&quot; locked=&quot;0&quot; pass=&quot;0&quot; class=&quot;SimpleLine&quot;>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;align_dash_pattern&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;capstyle&quot; value=&quot;square&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash&quot; value=&quot;5;2&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;draw_inside_polygon&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;joinstyle&quot; value=&quot;bevel&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_color&quot; value=&quot;60,60,60,255&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_style&quot; value=&quot;solid&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width&quot; value=&quot;0.3&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;ring_filter&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;tweak_dash_pattern_on_corners&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;use_custom_dash&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;width_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;prop v=&quot;0&quot; k=&quot;align_dash_pattern&quot;/>&lt;prop v=&quot;square&quot; k=&quot;capstyle&quot;/>&lt;prop v=&quot;5;2&quot; k=&quot;customdash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;customdash_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;customdash_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;dash_pattern_offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;dash_pattern_offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;dash_pattern_offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;draw_inside_polygon&quot;/>&lt;prop v=&quot;bevel&quot; k=&quot;joinstyle&quot;/>&lt;prop v=&quot;60,60,60,255&quot; k=&quot;line_color&quot;/>&lt;prop v=&quot;solid&quot; k=&quot;line_style&quot;/>&lt;prop v=&quot;0.3&quot; k=&quot;line_width&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;line_width_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;ring_filter&quot;/>&lt;prop v=&quot;0&quot; k=&quot;tweak_dash_pattern_on_corners&quot;/>&lt;prop v=&quot;0&quot; k=&quot;use_custom_dash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;width_map_unit_scale&quot;/>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;/layer>&lt;/symbol>" type="QString"/>
              <Option name="minLength" value="0" type="double"/>
              <Option name="minLengthMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="minLengthUnit" value="MM" type="QString"/>
              <Option name="offsetFromAnchor" value="0" type="double"/>
              <Option name="offsetFromAnchorMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromAnchorUnit" value="MM" type="QString"/>
              <Option name="offsetFromLabel" value="0" type="double"/>
              <Option name="offsetFromLabelMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromLabelUnit" value="MM" type="QString"/>
            </Option>
          </callout>
        </settings>
      </rule>
      <rule filter="ELSE" description="Polygon labels" scalemindenom="1" scalemaxdenom="7500" key="{f87710ef-8633-44c5-8a8e-faac09a4d7d8}">
        <settings calloutType="simple">
          <text-style fontItalic="0" previewBkgrdColor="0,0,0,255" fontSizeMapUnitScale="3x:0,0,0,0,0,0" fontSize="8.25" fontFamily="MS Shell Dlg 2" blendMode="0" textColor="0,238,38,255" namedStyle="Regular" fontLetterSpacing="0" allowHtml="0" isExpression="0" fontSizeUnit="Point" fontWordSpacing="0" textOpacity="1" fieldName="job_no" textOrientation="horizontal" multilineHeight="1" useSubstitutions="0" fontWeight="50" capitalization="0" fontUnderline="0" fontKerning="1" fontStrikeout="0">
            <text-buffer bufferOpacity="1" bufferSizeMapUnitScale="3x:0,0,0,0,0,0" bufferNoFill="0" bufferSizeUnits="MM" bufferColor="89,89,89,255" bufferJoinStyle="128" bufferSize="1" bufferDraw="1" bufferBlendMode="0"/>
            <text-mask maskType="0" maskSize="0" maskEnabled="0" maskSizeMapUnitScale="3x:0,0,0,0,0,0" maskOpacity="1" maskJoinStyle="128" maskSizeUnits="MM" maskedSymbolLayers=""/>
            <background shapeOpacity="1" shapeRadiiY="0" shapeSizeType="0" shapeDraw="0" shapeRadiiX="0" shapeBorderWidth="0" shapeOffsetY="0" shapeOffsetUnit="MM" shapeSizeY="0" shapeBlendMode="0" shapeRadiiMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthUnit="MM" shapeRotationType="0" shapeBorderColor="128,128,128,255" shapeRadiiUnit="MM" shapeOffsetMapUnitScale="3x:0,0,0,0,0,0" shapeRotation="0" shapeSizeUnit="MM" shapeSVGFile="" shapeFillColor="255,255,255,255" shapeSizeX="0" shapeOffsetX="0" shapeType="0" shapeSizeMapUnitScale="3x:0,0,0,0,0,0" shapeBorderWidthMapUnitScale="3x:0,0,0,0,0,0" shapeJoinStyle="64"/>
            <shadow shadowRadiusUnit="MM" shadowRadiusAlphaOnly="0" shadowOffsetGlobal="1" shadowRadius="1.5" shadowBlendMode="6" shadowDraw="0" shadowOffsetMapUnitScale="3x:0,0,0,0,0,0" shadowColor="0,0,0,255" shadowOffsetAngle="135" shadowOffsetDist="1" shadowUnder="0" shadowOpacity="0.7" shadowOffsetUnit="MM" shadowRadiusMapUnitScale="3x:0,0,0,0,0,0" shadowScale="100"/>
            <dd_properties>
              <Option type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
            </dd_properties>
            <substitutions/>
          </text-style>
          <text-format leftDirectionSymbol="&lt;" multilineAlign="1" wrapChar="" addDirectionSymbol="0" plussign="0" useMaxLineLengthForAutoWrap="1" placeDirectionSymbol="0" formatNumbers="0" decimals="3" reverseDirectionSymbol="0" autoWrapLength="0" rightDirectionSymbol=">"/>
          <placement overrunDistanceMapUnitScale="3x:0,0,0,0,0,0" layerType="UnknownGeometry" placement="0" overrunDistanceUnit="MM" geometryGeneratorType="PointGeometry" centroidWhole="0" distMapUnitScale="3x:0,0,0,0,0,0" fitInPolygonOnly="0" geometryGeneratorEnabled="0" placementFlags="10" priority="5" dist="6" lineAnchorType="0" labelOffsetMapUnitScale="3x:0,0,0,0,0,0" offsetType="0" distUnits="MM" maxCurvedCharAngleIn="25" offsetUnits="MapUnit" lineAnchorPercent="0.5" repeatDistanceUnits="MM" geometryGenerator="" preserveRotation="1" repeatDistanceMapUnitScale="3x:0,0,0,0,0,0" repeatDistance="0" centroidInside="1" overrunDistance="0" yOffset="0" polygonPlacementFlags="2" predefinedPositionOrder="TR,TL,BR,BL,R,L,TSR,BSR" quadOffset="4" xOffset="0" maxCurvedCharAngleOut="-25" rotationAngle="0"/>
          <rendering upsidedownLabels="0" mergeLines="0" maxNumLabels="2000" obstacle="1" displayAll="0" fontLimitPixelSize="0" zIndex="0" scaleMax="10000000" limitNumLabels="0" minFeatureSize="0" fontMinPixelSize="3" scaleVisibility="0" drawLabels="1" obstacleFactor="1" fontMaxPixelSize="10000" scaleMin="1" obstacleType="0" labelPerPart="0"/>
          <dd_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </dd_properties>
          <callout type="simple">
            <Option type="Map">
              <Option name="anchorPoint" value="pole_of_inaccessibility" type="QString"/>
              <Option name="ddProperties" type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
              <Option name="drawToAllParts" value="false" type="bool"/>
              <Option name="enabled" value="0" type="QString"/>
              <Option name="labelAnchorPoint" value="point_on_exterior" type="QString"/>
              <Option name="lineSymbol" value="&lt;symbol name=&quot;symbol&quot; alpha=&quot;1&quot; type=&quot;line&quot; force_rhr=&quot;0&quot; clip_to_extent=&quot;1&quot;>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;layer enabled=&quot;1&quot; locked=&quot;0&quot; pass=&quot;0&quot; class=&quot;SimpleLine&quot;>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;align_dash_pattern&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;capstyle&quot; value=&quot;square&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash&quot; value=&quot;5;2&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;customdash_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;dash_pattern_offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;draw_inside_polygon&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;joinstyle&quot; value=&quot;bevel&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_color&quot; value=&quot;60,60,60,255&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_style&quot; value=&quot;solid&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width&quot; value=&quot;0.3&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;line_width_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;offset_unit&quot; value=&quot;MM&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;ring_filter&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;tweak_dash_pattern_on_corners&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;use_custom_dash&quot; value=&quot;0&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;width_map_unit_scale&quot; value=&quot;3x:0,0,0,0,0,0&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;prop v=&quot;0&quot; k=&quot;align_dash_pattern&quot;/>&lt;prop v=&quot;square&quot; k=&quot;capstyle&quot;/>&lt;prop v=&quot;5;2&quot; k=&quot;customdash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;customdash_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;customdash_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;dash_pattern_offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;dash_pattern_offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;dash_pattern_offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;draw_inside_polygon&quot;/>&lt;prop v=&quot;bevel&quot; k=&quot;joinstyle&quot;/>&lt;prop v=&quot;60,60,60,255&quot; k=&quot;line_color&quot;/>&lt;prop v=&quot;solid&quot; k=&quot;line_style&quot;/>&lt;prop v=&quot;0.3&quot; k=&quot;line_width&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;line_width_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;offset&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;offset_map_unit_scale&quot;/>&lt;prop v=&quot;MM&quot; k=&quot;offset_unit&quot;/>&lt;prop v=&quot;0&quot; k=&quot;ring_filter&quot;/>&lt;prop v=&quot;0&quot; k=&quot;tweak_dash_pattern_on_corners&quot;/>&lt;prop v=&quot;0&quot; k=&quot;use_custom_dash&quot;/>&lt;prop v=&quot;3x:0,0,0,0,0,0&quot; k=&quot;width_map_unit_scale&quot;/>&lt;data_defined_properties>&lt;Option type=&quot;Map&quot;>&lt;Option name=&quot;name&quot; value=&quot;&quot; type=&quot;QString&quot;/>&lt;Option name=&quot;properties&quot;/>&lt;Option name=&quot;type&quot; value=&quot;collection&quot; type=&quot;QString&quot;/>&lt;/Option>&lt;/data_defined_properties>&lt;/layer>&lt;/symbol>" type="QString"/>
              <Option name="minLength" value="0" type="double"/>
              <Option name="minLengthMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="minLengthUnit" value="MM" type="QString"/>
              <Option name="offsetFromAnchor" value="0" type="double"/>
              <Option name="offsetFromAnchorMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromAnchorUnit" value="MM" type="QString"/>
              <Option name="offsetFromLabel" value="0" type="double"/>
              <Option name="offsetFromLabelMapUnitScale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offsetFromLabelUnit" value="MM" type="QString"/>
            </Option>
          </callout>
        </settings>
      </rule>
    </rules>
  </labeling>
  <customproperties>
    <property value="&quot;job_no&quot;" key="dualview/previewExpressions"/>
    <property value="0" key="embeddedWidgets/count"/>
    <property key="variableNames"/>
    <property key="variableValues"/>
  </customproperties>
  <blendMode>6</blendMode>
  <featureBlendMode>0</featureBlendMode>
  <layerOpacity>0.25</layerOpacity>
  <SingleCategoryDiagramRenderer diagramType="Histogram" attributeLegend="1">
    <DiagramCategory spacing="0" sizeScale="3x:0,0,0,0,0,0" labelPlacementMethod="XHeight" direction="1" penWidth="0" rotationOffset="270" enabled="0" backgroundColor="#ffffff" minimumSize="0" minScaleDenominator="0" scaleDependency="Area" spacingUnit="MM" spacingUnitScale="3x:0,0,0,0,0,0" height="15" barWidth="5" penColor="#000000" width="15" opacity="1" lineSizeType="MM" penAlpha="255" lineSizeScale="3x:0,0,0,0,0,0" sizeType="MM" showAxis="0" maxScaleDenominator="1e+08" scaleBasedVisibility="0" backgroundAlpha="255" diagramOrientation="Up">
      <fontProperties description="MS Shell Dlg 2,8.25,-1,5,50,0,0,0,0,0" style=""/>
      <attribute label="" color="#000000" field=""/>
      <axisSymbol>
        <symbol name="" alpha="1" type="line" force_rhr="0" clip_to_extent="1">
          <data_defined_properties>
            <Option type="Map">
              <Option name="name" value="" type="QString"/>
              <Option name="properties"/>
              <Option name="type" value="collection" type="QString"/>
            </Option>
          </data_defined_properties>
          <layer enabled="1" locked="0" pass="0" class="SimpleLine">
            <Option type="Map">
              <Option name="align_dash_pattern" value="0" type="QString"/>
              <Option name="capstyle" value="square" type="QString"/>
              <Option name="customdash" value="5;2" type="QString"/>
              <Option name="customdash_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="customdash_unit" value="MM" type="QString"/>
              <Option name="dash_pattern_offset" value="0" type="QString"/>
              <Option name="dash_pattern_offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="dash_pattern_offset_unit" value="MM" type="QString"/>
              <Option name="draw_inside_polygon" value="0" type="QString"/>
              <Option name="joinstyle" value="bevel" type="QString"/>
              <Option name="line_color" value="35,35,35,255" type="QString"/>
              <Option name="line_style" value="solid" type="QString"/>
              <Option name="line_width" value="0.26" type="QString"/>
              <Option name="line_width_unit" value="MM" type="QString"/>
              <Option name="offset" value="0" type="QString"/>
              <Option name="offset_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
              <Option name="offset_unit" value="MM" type="QString"/>
              <Option name="ring_filter" value="0" type="QString"/>
              <Option name="tweak_dash_pattern_on_corners" value="0" type="QString"/>
              <Option name="use_custom_dash" value="0" type="QString"/>
              <Option name="width_map_unit_scale" value="3x:0,0,0,0,0,0" type="QString"/>
            </Option>
            <prop v="0" k="align_dash_pattern"/>
            <prop v="square" k="capstyle"/>
            <prop v="5;2" k="customdash"/>
            <prop v="3x:0,0,0,0,0,0" k="customdash_map_unit_scale"/>
            <prop v="MM" k="customdash_unit"/>
            <prop v="0" k="dash_pattern_offset"/>
            <prop v="3x:0,0,0,0,0,0" k="dash_pattern_offset_map_unit_scale"/>
            <prop v="MM" k="dash_pattern_offset_unit"/>
            <prop v="0" k="draw_inside_polygon"/>
            <prop v="bevel" k="joinstyle"/>
            <prop v="35,35,35,255" k="line_color"/>
            <prop v="solid" k="line_style"/>
            <prop v="0.26" k="line_width"/>
            <prop v="MM" k="line_width_unit"/>
            <prop v="0" k="offset"/>
            <prop v="3x:0,0,0,0,0,0" k="offset_map_unit_scale"/>
            <prop v="MM" k="offset_unit"/>
            <prop v="0" k="ring_filter"/>
            <prop v="0" k="tweak_dash_pattern_on_corners"/>
            <prop v="0" k="use_custom_dash"/>
            <prop v="3x:0,0,0,0,0,0" k="width_map_unit_scale"/>
            <data_defined_properties>
              <Option type="Map">
                <Option name="name" value="" type="QString"/>
                <Option name="properties"/>
                <Option name="type" value="collection" type="QString"/>
              </Option>
            </data_defined_properties>
          </layer>
        </symbol>
      </axisSymbol>
    </DiagramCategory>
  </SingleCategoryDiagramRenderer>
  <DiagramLayerSettings placement="0" dist="0" linePlacementFlags="2" showAll="1" obstacle="0" zIndex="0" priority="0">
    <properties>
      <Option type="Map">
        <Option name="name" value="" type="QString"/>
        <Option name="properties"/>
        <Option name="type" value="collection" type="QString"/>
      </Option>
    </properties>
  </DiagramLayerSettings>
  <geometryOptions removeDuplicateNodes="0" geometryPrecision="0">
    <activeChecks/>
    <checkConfiguration type="Map">
      <Option name="QgsGeometryGapCheck" type="Map">
        <Option name="allowedGapsBuffer" value="0" type="double"/>
        <Option name="allowedGapsEnabled" value="false" type="bool"/>
        <Option name="allowedGapsLayer" value="" type="QString"/>
      </Option>
    </checkConfiguration>
  </geometryOptions>
  <legend type="default-vector"/>
  <referencedLayers/>
  <fieldConfiguration>
    <field name="sid" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="id" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="map_bk_lot" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="job_no" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="rev_no" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="old_plan_no" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="job_type" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="BRS" value="BRS" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="SDP" value="SDP" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="BRSDP" value="BRSDP" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="FEMA" value="FEMA" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="MIS" value="MIS" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Research" value="Research" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Flag Line" value="Flag Line" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Stake Line" value="Stake Line" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Stake Out" value="Stake Out" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Subdivision" value="Subdivision" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Route Survey" value="Route Survey" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Bathymetric Survey" value="Bathymetric Survey" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="As-built" value="As-built" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Affidavit" value="Affidavit" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Surveyors Report" value="Surveyors Report" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Other Job" value="Other Job" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="job_desc" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="folder_name" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="client_name" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="contact_type" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="contact_addr" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="locus_addr" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="town" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="state" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="phone_mobile" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="phone_work" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="phone_home" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="primary_contact" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="email_primary" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="email_secondary" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="recorded_by" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="planbook_page" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="folder_present" configurationFlags="None">
      <editWidget type="CheckBox">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="active" configurationFlags="None">
      <editWidget type="CheckBox">
        <config>
          <Option type="Map">
            <Option name="CheckedState" value="" type="QString"/>
            <Option name="UncheckedState" value="" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="pins_set" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="N/A" value="N/A" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="NO" value="NO" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="YES" value="YES" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="date_recorded" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_requested" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_fw_sched" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_due" configurationFlags="None">
      <editWidget type="DateTime">
        <config>
          <Option type="Map">
            <Option name="allow_null" value="true" type="bool"/>
            <Option name="calendar_popup" value="true" type="bool"/>
            <Option name="display_format" value="yyyy-MM-dd" type="QString"/>
            <Option name="field_format" value="yyyy-MM-dd" type="QString"/>
            <Option name="field_iso_format" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="date_estimate_sent" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_dep" configurationFlags="None">
      <editWidget type="DateTime">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="hrs_rs_est" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="hrs_rs_comp" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="hrs_fw_est" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="hrs_fw_comp" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="hrs_cad_est" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="hrs_cad_comp" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="hrs_misc_est" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="hrs_misc_comp" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="rate_fw" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="rate_cad" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="rate_rs" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="rate_misc" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="amt_fw" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="amt_rs" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="amt_cad" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="amt_misc" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="amt_total" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="amt_dep" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="date_prelim" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_finalplans" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_mylar" configurationFlags="None">
      <editWidget type="DateTime">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_deeddesc" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_pins" configurationFlags="None">
      <editWidget type="DateTime">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_fw" configurationFlags="None">
      <editWidget type="DateTime">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_cad" configurationFlags="None">
      <editWidget type="DateTime">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="copies_prelim" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="copies_finalplans" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="copies_mylar" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="copies_deeddesc" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="copies_pins" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="copies_fw" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="copies_cad" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="to_prelim" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="to_finalplans" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="to_mylar" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="to_deeddesc" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="to_pins" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="to_fw" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="to_cad" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="date_invoice1" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_invoice2" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="date_invoice3" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="amt_invoice1" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="amt_invoice2" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="amt_invoice3" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="lowtide_hrs" configurationFlags="None">
      <editWidget type="Range">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="lowtide" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="False" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="perimeter" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="area" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="abutters" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="objectid" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="county" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="zipcode" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="lat_lon" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="sPerimeter" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="old_plan" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="plan_no" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="job" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="client_role" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="folder_type" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="estimate" configurationFlags="None">
      <editWidget type="CheckBox">
        <config>
          <Option type="Map">
            <Option name="CheckedState" value="" type="QString"/>
            <Option name="UncheckedState" value="" type="QString"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="objectid3" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="jobSubtype" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="Proposed addition" value="Proposed addition" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Conveyance parcel" value="Conveyance parcel" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Parcel split" value="Parcel split" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="ReFinance" value="ReFinance" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Purchase" value="Purchase" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Sale" value="Sale" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Right of Way" value="Right of Way" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Site work" value="Site work" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Inspection" value="Inspection" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Conservation" value="Conservation" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Aerial" value="Aerial" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Site" value="Site" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Historical" value="Historical" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Archaeological" value="Archaeological" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Family" value="Family" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="House/Bldg" value="House/Bldg" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Boat" value="Boat" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Anthropological" value="Anthropological" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Road" value="Road" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Utility" value="Utility" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Access/Easement" value="Access/Easement" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Map" value="Map" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="supp_type" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="P" value="P" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="M" value="M" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="R" value="R" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="K" value="K" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="D" value="D" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Q" value="Q" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="T" value="T" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="H" value="H" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="O" value="O" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="X" value="X" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="F" value="F" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="B" value="B" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="document_subtype" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="deed" value="deed" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="road book" value="road book" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="county commissioner report" value="county commissioner report" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="town warrant results" value="town warrant results" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="probate document" value="probate document" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="mdot state aid road list" value="mdot state aid road list" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="agreement" value="agreement" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="affadavit" value="affadavit" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="court judgement" value="court judgement" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="design_type" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="architectural" value="architectural" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="engineering" value="engineering" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="designer" value="designer" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="artist" value="artist" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="sketch" value="sketch" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="scale" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="map_type" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="hydrographic" value="hydrographic" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="bathymetric" value="bathymetric" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="town" value="town" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="county" value="county" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="state" value="state" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="country" value="country" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="world" value="world" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="sketch" value="sketch" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="client drafted" value="client drafted" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="plat" value="plat" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="navigation" value="navigation" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="gravimetric" value="gravimetric" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="map_subtype" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="historic note" value="historic note" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="observance" value="observance" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="agreement" value="agreement" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="collaboration" value="collaboration" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="census" value="census" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="study" value="study" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="planning" value="planning" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="archive" value="archive" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="advertisement" value="advertisement" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="snapshot" value="snapshot" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="pls_no" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="record_jurisdiction" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="Androscoggin" value="Androscoggin" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Aroostook" value="Aroostook" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Cumberland" value="Cumberland" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Franklin" value="Franklin" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Hancock" value="Hancock" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Kennebec" value="Kennebec" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Knox" value="Knox" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Lincoln" value="Lincoln" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Oxford" value="Oxford" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Penobscot" value="Penobscot" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Piscataquis" value="Piscataquis" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Sagadahoc" value="Sagadahoc" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Somerset" value="Somerset" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Waldo" value="Waldo" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Washington" value="Washington" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="York" value="York" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Massachussetts" value="Massachussetts" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="" value="" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="record_office" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="Registry of deeds" value="Registry of deeds" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Town office" value="Town office" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Probate" value="Probate" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Clerk of court" value="Clerk of court" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Library of Congress" value="Library of Congress" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="State archives" value="State archives" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="DoT" value="DoT" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="Mass. archives" value="Mass. archives" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="obtained_from" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="client" value="client" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="house" value="house" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="found on property" value="found on property" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other surveyor" value="other surveyor" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="parole evidence" value="parole evidence" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="personal evidence" value="personal evidence" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="self created" value="self created" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="crew member" value="crew member" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="crew chief" value="crew chief" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="draftsperson" value="draftsperson" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="county courthouse" value="county courthouse" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="vault" value="vault" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="historic society" value="historic society" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="civic society" value="civic society" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="museum" value="museum" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="found other" value="found other" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="quality" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="great" value="great" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="good" value="good" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="fair" value="fair" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="bad" value="bad" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="media" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="vector" value="vector" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="raster" value="raster" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="original" value="original" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="mylar scan" value="mylar scan" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="paper scan" value="paper scan" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="other" value="other" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="color" configurationFlags="None">
      <editWidget type="ValueMap">
        <config>
          <Option type="Map">
            <Option name="map" type="List">
              <Option type="Map">
                <Option name="no" value="no" type="QString"/>
              </Option>
              <Option type="Map">
                <Option name="yes" value="yes" type="QString"/>
              </Option>
            </Option>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="author" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="objectType" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option type="Map">
            <Option name="IsMultiline" value="false" type="bool"/>
            <Option name="UseHtml" value="false" type="bool"/>
          </Option>
        </config>
      </editWidget>
    </field>
    <field name="extension" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="completed" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
    <field name="zdistrict" configurationFlags="None">
      <editWidget type="TextEdit">
        <config>
          <Option/>
        </config>
      </editWidget>
    </field>
  </fieldConfiguration>
  <aliases>
    <alias name="" index="0" field="sid"/>
    <alias name="" index="1" field="id"/>
    <alias name="" index="2" field="map_bk_lot"/>
    <alias name="supp_no" index="3" field="job_no"/>
    <alias name="" index="4" field="rev_no"/>
    <alias name="" index="5" field="old_plan_no"/>
    <alias name="" index="6" field="job_type"/>
    <alias name="" index="7" field="job_desc"/>
    <alias name="" index="8" field="folder_name"/>
    <alias name="" index="9" field="client_name"/>
    <alias name="" index="10" field="contact_type"/>
    <alias name="" index="11" field="contact_addr"/>
    <alias name="" index="12" field="locus_addr"/>
    <alias name="" index="13" field="town"/>
    <alias name="" index="14" field="state"/>
    <alias name="" index="15" field="phone_mobile"/>
    <alias name="" index="16" field="phone_work"/>
    <alias name="" index="17" field="phone_home"/>
    <alias name="" index="18" field="primary_contact"/>
    <alias name="" index="19" field="email_primary"/>
    <alias name="" index="20" field="email_secondary"/>
    <alias name="" index="21" field="recorded_by"/>
    <alias name="" index="22" field="planbook_page"/>
    <alias name="" index="23" field="folder_present"/>
    <alias name="" index="24" field="active"/>
    <alias name="" index="25" field="pins_set"/>
    <alias name="" index="26" field="date_recorded"/>
    <alias name="" index="27" field="date_requested"/>
    <alias name="" index="28" field="date_fw_sched"/>
    <alias name="" index="29" field="date_due"/>
    <alias name="" index="30" field="date_estimate_sent"/>
    <alias name="" index="31" field="date_dep"/>
    <alias name="" index="32" field="hrs_rs_est"/>
    <alias name="" index="33" field="hrs_rs_comp"/>
    <alias name="" index="34" field="hrs_fw_est"/>
    <alias name="" index="35" field="hrs_fw_comp"/>
    <alias name="" index="36" field="hrs_cad_est"/>
    <alias name="" index="37" field="hrs_cad_comp"/>
    <alias name="" index="38" field="hrs_misc_est"/>
    <alias name="" index="39" field="hrs_misc_comp"/>
    <alias name="" index="40" field="rate_fw"/>
    <alias name="" index="41" field="rate_cad"/>
    <alias name="" index="42" field="rate_rs"/>
    <alias name="" index="43" field="rate_misc"/>
    <alias name="" index="44" field="amt_fw"/>
    <alias name="" index="45" field="amt_rs"/>
    <alias name="" index="46" field="amt_cad"/>
    <alias name="" index="47" field="amt_misc"/>
    <alias name="" index="48" field="amt_total"/>
    <alias name="" index="49" field="amt_dep"/>
    <alias name="" index="50" field="date_prelim"/>
    <alias name="" index="51" field="date_finalplans"/>
    <alias name="" index="52" field="date_mylar"/>
    <alias name="" index="53" field="date_deeddesc"/>
    <alias name="" index="54" field="date_pins"/>
    <alias name="" index="55" field="date_fw"/>
    <alias name="" index="56" field="date_cad"/>
    <alias name="" index="57" field="copies_prelim"/>
    <alias name="" index="58" field="copies_finalplans"/>
    <alias name="" index="59" field="copies_mylar"/>
    <alias name="" index="60" field="copies_deeddesc"/>
    <alias name="" index="61" field="copies_pins"/>
    <alias name="" index="62" field="copies_fw"/>
    <alias name="" index="63" field="copies_cad"/>
    <alias name="" index="64" field="to_prelim"/>
    <alias name="" index="65" field="to_finalplans"/>
    <alias name="" index="66" field="to_mylar"/>
    <alias name="" index="67" field="to_deeddesc"/>
    <alias name="" index="68" field="to_pins"/>
    <alias name="" index="69" field="to_fw"/>
    <alias name="" index="70" field="to_cad"/>
    <alias name="" index="71" field="date_invoice1"/>
    <alias name="" index="72" field="date_invoice2"/>
    <alias name="" index="73" field="date_invoice3"/>
    <alias name="" index="74" field="amt_invoice1"/>
    <alias name="" index="75" field="amt_invoice2"/>
    <alias name="" index="76" field="amt_invoice3"/>
    <alias name="" index="77" field="lowtide_hrs"/>
    <alias name="" index="78" field="lowtide"/>
    <alias name="" index="79" field="perimeter"/>
    <alias name="" index="80" field="area"/>
    <alias name="" index="81" field="abutters"/>
    <alias name="" index="82" field="objectid"/>
    <alias name="" index="83" field="county"/>
    <alias name="" index="84" field="zipcode"/>
    <alias name="" index="85" field="lat_lon"/>
    <alias name="" index="86" field="sPerimeter"/>
    <alias name="" index="87" field="old_plan"/>
    <alias name="" index="88" field="plan_no"/>
    <alias name="" index="89" field="job"/>
    <alias name="" index="90" field="client_role"/>
    <alias name="" index="91" field="folder_type"/>
    <alias name="" index="92" field="estimate"/>
    <alias name="" index="93" field="objectid3"/>
    <alias name="" index="94" field="jobSubtype"/>
    <alias name="" index="95" field="supp_type"/>
    <alias name="" index="96" field="document_subtype"/>
    <alias name="" index="97" field="design_type"/>
    <alias name="" index="98" field="scale"/>
    <alias name="" index="99" field="map_type"/>
    <alias name="" index="100" field="map_subtype"/>
    <alias name="" index="101" field="pls_no"/>
    <alias name="" index="102" field="record_jurisdiction"/>
    <alias name="" index="103" field="record_office"/>
    <alias name="" index="104" field="obtained_from"/>
    <alias name="" index="105" field="quality"/>
    <alias name="" index="106" field="media"/>
    <alias name="" index="107" field="color"/>
    <alias name="" index="108" field="author"/>
    <alias name="" index="109" field="objectType"/>
    <alias name="" index="110" field="extension"/>
    <alias name="" index="111" field="completed"/>
    <alias name="" index="112" field="zdistrict"/>
  </aliases>
  <defaults>
    <default applyOnUpdate="0" expression="" field="sid"/>
    <default applyOnUpdate="0" expression="" field="id"/>
    <default applyOnUpdate="0" expression="" field="map_bk_lot"/>
    <default applyOnUpdate="0" expression="" field="job_no"/>
    <default applyOnUpdate="0" expression="" field="rev_no"/>
    <default applyOnUpdate="0" expression="" field="old_plan_no"/>
    <default applyOnUpdate="0" expression="" field="job_type"/>
    <default applyOnUpdate="0" expression="" field="job_desc"/>
    <default applyOnUpdate="0" expression="" field="folder_name"/>
    <default applyOnUpdate="0" expression="" field="client_name"/>
    <default applyOnUpdate="0" expression="" field="contact_type"/>
    <default applyOnUpdate="0" expression="" field="contact_addr"/>
    <default applyOnUpdate="0" expression="" field="locus_addr"/>
    <default applyOnUpdate="0" expression="" field="town"/>
    <default applyOnUpdate="0" expression="ME" field="state"/>
    <default applyOnUpdate="0" expression="" field="phone_mobile"/>
    <default applyOnUpdate="0" expression="" field="phone_work"/>
    <default applyOnUpdate="0" expression="" field="phone_home"/>
    <default applyOnUpdate="0" expression="" field="primary_contact"/>
    <default applyOnUpdate="0" expression="" field="email_primary"/>
    <default applyOnUpdate="0" expression="" field="email_secondary"/>
    <default applyOnUpdate="0" expression="" field="recorded_by"/>
    <default applyOnUpdate="0" expression="" field="planbook_page"/>
    <default applyOnUpdate="0" expression="" field="folder_present"/>
    <default applyOnUpdate="0" expression="" field="active"/>
    <default applyOnUpdate="0" expression="" field="pins_set"/>
    <default applyOnUpdate="0" expression="" field="date_recorded"/>
    <default applyOnUpdate="0" expression="" field="date_requested"/>
    <default applyOnUpdate="0" expression="" field="date_fw_sched"/>
    <default applyOnUpdate="0" expression="" field="date_due"/>
    <default applyOnUpdate="0" expression="" field="date_estimate_sent"/>
    <default applyOnUpdate="0" expression="" field="date_dep"/>
    <default applyOnUpdate="0" expression="" field="hrs_rs_est"/>
    <default applyOnUpdate="0" expression="" field="hrs_rs_comp"/>
    <default applyOnUpdate="0" expression="" field="hrs_fw_est"/>
    <default applyOnUpdate="0" expression="" field="hrs_fw_comp"/>
    <default applyOnUpdate="0" expression="" field="hrs_cad_est"/>
    <default applyOnUpdate="0" expression="" field="hrs_cad_comp"/>
    <default applyOnUpdate="0" expression="" field="hrs_misc_est"/>
    <default applyOnUpdate="0" expression="" field="hrs_misc_comp"/>
    <default applyOnUpdate="0" expression="" field="rate_fw"/>
    <default applyOnUpdate="0" expression="" field="rate_cad"/>
    <default applyOnUpdate="0" expression="" field="rate_rs"/>
    <default applyOnUpdate="0" expression="" field="rate_misc"/>
    <default applyOnUpdate="0" expression="" field="amt_fw"/>
    <default applyOnUpdate="0" expression="" field="amt_rs"/>
    <default applyOnUpdate="0" expression="" field="amt_cad"/>
    <default applyOnUpdate="0" expression="" field="amt_misc"/>
    <default applyOnUpdate="0" expression="" field="amt_total"/>
    <default applyOnUpdate="0" expression="" field="amt_dep"/>
    <default applyOnUpdate="0" expression="" field="date_prelim"/>
    <default applyOnUpdate="0" expression="" field="date_finalplans"/>
    <default applyOnUpdate="0" expression="" field="date_mylar"/>
    <default applyOnUpdate="0" expression="" field="date_deeddesc"/>
    <default applyOnUpdate="0" expression="" field="date_pins"/>
    <default applyOnUpdate="0" expression="" field="date_fw"/>
    <default applyOnUpdate="0" expression="" field="date_cad"/>
    <default applyOnUpdate="0" expression="" field="copies_prelim"/>
    <default applyOnUpdate="0" expression="" field="copies_finalplans"/>
    <default applyOnUpdate="0" expression="" field="copies_mylar"/>
    <default applyOnUpdate="0" expression="" field="copies_deeddesc"/>
    <default applyOnUpdate="0" expression="" field="copies_pins"/>
    <default applyOnUpdate="0" expression="" field="copies_fw"/>
    <default applyOnUpdate="0" expression="" field="copies_cad"/>
    <default applyOnUpdate="0" expression="" field="to_prelim"/>
    <default applyOnUpdate="0" expression="" field="to_finalplans"/>
    <default applyOnUpdate="0" expression="" field="to_mylar"/>
    <default applyOnUpdate="0" expression="" field="to_deeddesc"/>
    <default applyOnUpdate="0" expression="" field="to_pins"/>
    <default applyOnUpdate="0" expression="" field="to_fw"/>
    <default applyOnUpdate="0" expression="" field="to_cad"/>
    <default applyOnUpdate="0" expression="" field="date_invoice1"/>
    <default applyOnUpdate="0" expression="" field="date_invoice2"/>
    <default applyOnUpdate="0" expression="" field="date_invoice3"/>
    <default applyOnUpdate="0" expression="" field="amt_invoice1"/>
    <default applyOnUpdate="0" expression="" field="amt_invoice2"/>
    <default applyOnUpdate="0" expression="" field="amt_invoice3"/>
    <default applyOnUpdate="0" expression="" field="lowtide_hrs"/>
    <default applyOnUpdate="0" expression="" field="lowtide"/>
    <default applyOnUpdate="1" expression="$perimeter" field="perimeter"/>
    <default applyOnUpdate="1" expression="($area * 0.00002295682)" field="area"/>
    <default applyOnUpdate="0" expression="" field="abutters"/>
    <default applyOnUpdate="0" expression="" field="objectid"/>
    <default applyOnUpdate="0" expression="" field="county"/>
    <default applyOnUpdate="0" expression="" field="zipcode"/>
    <default applyOnUpdate="0" expression="y(transform($geometry,  layer_property( 'brs_supplementals', 'crs'), 'EPSG:4326')) || ',' || x(transform($geometry,  layer_property( 'brs_supplementals', 'crs'), 'EPSG:4326'))" field="lat_lon"/>
    <default applyOnUpdate="1" expression="format_number($perimeter,0)" field="sPerimeter"/>
    <default applyOnUpdate="0" expression="" field="old_plan"/>
    <default applyOnUpdate="0" expression="" field="plan_no"/>
    <default applyOnUpdate="0" expression="" field="job"/>
    <default applyOnUpdate="0" expression="" field="client_role"/>
    <default applyOnUpdate="0" expression="" field="folder_type"/>
    <default applyOnUpdate="0" expression="" field="estimate"/>
    <default applyOnUpdate="0" expression="" field="objectid3"/>
    <default applyOnUpdate="0" expression="" field="jobSubtype"/>
    <default applyOnUpdate="0" expression="" field="supp_type"/>
    <default applyOnUpdate="0" expression="" field="document_subtype"/>
    <default applyOnUpdate="0" expression="" field="design_type"/>
    <default applyOnUpdate="0" expression="" field="scale"/>
    <default applyOnUpdate="0" expression="" field="map_type"/>
    <default applyOnUpdate="0" expression="" field="map_subtype"/>
    <default applyOnUpdate="0" expression="" field="pls_no"/>
    <default applyOnUpdate="0" expression="" field="record_jurisdiction"/>
    <default applyOnUpdate="0" expression="" field="record_office"/>
    <default applyOnUpdate="0" expression="" field="obtained_from"/>
    <default applyOnUpdate="0" expression="" field="quality"/>
    <default applyOnUpdate="0" expression="" field="media"/>
    <default applyOnUpdate="0" expression="" field="color"/>
    <default applyOnUpdate="0" expression="''" field="author"/>
    <default applyOnUpdate="0" expression="" field="objectType"/>
    <default applyOnUpdate="0" expression="" field="extension"/>
    <default applyOnUpdate="0" expression="" field="completed"/>
    <default applyOnUpdate="0" expression="" field="zdistrict"/>
  </defaults>
  <constraints>
    <constraint notnull_strength="1" constraints="3" unique_strength="1" exp_strength="0" field="sid"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="id"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="map_bk_lot"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="job_no"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="rev_no"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="old_plan_no"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="job_type"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="job_desc"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="folder_name"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="client_name"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="contact_type"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="contact_addr"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="locus_addr"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="town"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="state"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="phone_mobile"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="phone_work"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="phone_home"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="primary_contact"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="email_primary"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="email_secondary"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="recorded_by"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="planbook_page"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="folder_present"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="active"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="pins_set"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_recorded"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_requested"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_fw_sched"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_due"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_estimate_sent"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_dep"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_rs_est"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_rs_comp"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_fw_est"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_fw_comp"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_cad_est"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_cad_comp"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_misc_est"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="hrs_misc_comp"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="rate_fw"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="rate_cad"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="rate_rs"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="rate_misc"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_fw"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_rs"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_cad"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_misc"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_total"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_dep"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_prelim"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_finalplans"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_mylar"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_deeddesc"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_pins"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_fw"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_cad"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_prelim"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_finalplans"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_mylar"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_deeddesc"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_pins"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_fw"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="copies_cad"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_prelim"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_finalplans"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_mylar"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_deeddesc"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_pins"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_fw"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="to_cad"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_invoice1"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_invoice2"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="date_invoice3"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_invoice1"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_invoice2"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="amt_invoice3"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="lowtide_hrs"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="lowtide"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="perimeter"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="area"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="abutters"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="objectid"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="county"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="zipcode"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="lat_lon"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="sPerimeter"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="old_plan"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="plan_no"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="job"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="client_role"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="folder_type"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="estimate"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="objectid3"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="jobSubtype"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="supp_type"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="document_subtype"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="design_type"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="scale"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="map_type"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="map_subtype"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="pls_no"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="record_jurisdiction"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="record_office"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="obtained_from"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="quality"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="media"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="color"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="author"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="objectType"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="extension"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="completed"/>
    <constraint notnull_strength="0" constraints="0" unique_strength="0" exp_strength="0" field="zdistrict"/>
  </constraints>
  <constraintExpressions>
    <constraint exp="" desc="" field="sid"/>
    <constraint exp="" desc="" field="id"/>
    <constraint exp="" desc="" field="map_bk_lot"/>
    <constraint exp="" desc="" field="job_no"/>
    <constraint exp="" desc="" field="rev_no"/>
    <constraint exp="" desc="" field="old_plan_no"/>
    <constraint exp="" desc="" field="job_type"/>
    <constraint exp="" desc="" field="job_desc"/>
    <constraint exp="" desc="" field="folder_name"/>
    <constraint exp="" desc="" field="client_name"/>
    <constraint exp="" desc="" field="contact_type"/>
    <constraint exp="" desc="" field="contact_addr"/>
    <constraint exp="" desc="" field="locus_addr"/>
    <constraint exp="" desc="" field="town"/>
    <constraint exp="" desc="" field="state"/>
    <constraint exp="" desc="" field="phone_mobile"/>
    <constraint exp="" desc="" field="phone_work"/>
    <constraint exp="" desc="" field="phone_home"/>
    <constraint exp="" desc="" field="primary_contact"/>
    <constraint exp="" desc="" field="email_primary"/>
    <constraint exp="" desc="" field="email_secondary"/>
    <constraint exp="" desc="" field="recorded_by"/>
    <constraint exp="" desc="" field="planbook_page"/>
    <constraint exp="" desc="" field="folder_present"/>
    <constraint exp="" desc="" field="active"/>
    <constraint exp="" desc="" field="pins_set"/>
    <constraint exp="" desc="" field="date_recorded"/>
    <constraint exp="" desc="" field="date_requested"/>
    <constraint exp="" desc="" field="date_fw_sched"/>
    <constraint exp="" desc="" field="date_due"/>
    <constraint exp="" desc="" field="date_estimate_sent"/>
    <constraint exp="" desc="" field="date_dep"/>
    <constraint exp="" desc="" field="hrs_rs_est"/>
    <constraint exp="" desc="" field="hrs_rs_comp"/>
    <constraint exp="" desc="" field="hrs_fw_est"/>
    <constraint exp="" desc="" field="hrs_fw_comp"/>
    <constraint exp="" desc="" field="hrs_cad_est"/>
    <constraint exp="" desc="" field="hrs_cad_comp"/>
    <constraint exp="" desc="" field="hrs_misc_est"/>
    <constraint exp="" desc="" field="hrs_misc_comp"/>
    <constraint exp="" desc="" field="rate_fw"/>
    <constraint exp="" desc="" field="rate_cad"/>
    <constraint exp="" desc="" field="rate_rs"/>
    <constraint exp="" desc="" field="rate_misc"/>
    <constraint exp="" desc="" field="amt_fw"/>
    <constraint exp="" desc="" field="amt_rs"/>
    <constraint exp="" desc="" field="amt_cad"/>
    <constraint exp="" desc="" field="amt_misc"/>
    <constraint exp="" desc="" field="amt_total"/>
    <constraint exp="" desc="" field="amt_dep"/>
    <constraint exp="" desc="" field="date_prelim"/>
    <constraint exp="" desc="" field="date_finalplans"/>
    <constraint exp="" desc="" field="date_mylar"/>
    <constraint exp="" desc="" field="date_deeddesc"/>
    <constraint exp="" desc="" field="date_pins"/>
    <constraint exp="" desc="" field="date_fw"/>
    <constraint exp="" desc="" field="date_cad"/>
    <constraint exp="" desc="" field="copies_prelim"/>
    <constraint exp="" desc="" field="copies_finalplans"/>
    <constraint exp="" desc="" field="copies_mylar"/>
    <constraint exp="" desc="" field="copies_deeddesc"/>
    <constraint exp="" desc="" field="copies_pins"/>
    <constraint exp="" desc="" field="copies_fw"/>
    <constraint exp="" desc="" field="copies_cad"/>
    <constraint exp="" desc="" field="to_prelim"/>
    <constraint exp="" desc="" field="to_finalplans"/>
    <constraint exp="" desc="" field="to_mylar"/>
    <constraint exp="" desc="" field="to_deeddesc"/>
    <constraint exp="" desc="" field="to_pins"/>
    <constraint exp="" desc="" field="to_fw"/>
    <constraint exp="" desc="" field="to_cad"/>
    <constraint exp="" desc="" field="date_invoice1"/>
    <constraint exp="" desc="" field="date_invoice2"/>
    <constraint exp="" desc="" field="date_invoice3"/>
    <constraint exp="" desc="" field="amt_invoice1"/>
    <constraint exp="" desc="" field="amt_invoice2"/>
    <constraint exp="" desc="" field="amt_invoice3"/>
    <constraint exp="" desc="" field="lowtide_hrs"/>
    <constraint exp="" desc="" field="lowtide"/>
    <constraint exp="" desc="" field="perimeter"/>
    <constraint exp="" desc="" field="area"/>
    <constraint exp="" desc="" field="abutters"/>
    <constraint exp="" desc="" field="objectid"/>
    <constraint exp="" desc="" field="county"/>
    <constraint exp="" desc="" field="zipcode"/>
    <constraint exp="" desc="" field="lat_lon"/>
    <constraint exp="" desc="" field="sPerimeter"/>
    <constraint exp="" desc="" field="old_plan"/>
    <constraint exp="" desc="" field="plan_no"/>
    <constraint exp="" desc="" field="job"/>
    <constraint exp="" desc="" field="client_role"/>
    <constraint exp="" desc="" field="folder_type"/>
    <constraint exp="" desc="" field="estimate"/>
    <constraint exp="" desc="" field="objectid3"/>
    <constraint exp="" desc="" field="jobSubtype"/>
    <constraint exp="" desc="" field="supp_type"/>
    <constraint exp="" desc="" field="document_subtype"/>
    <constraint exp="" desc="" field="design_type"/>
    <constraint exp="" desc="" field="scale"/>
    <constraint exp="" desc="" field="map_type"/>
    <constraint exp="" desc="" field="map_subtype"/>
    <constraint exp="" desc="" field="pls_no"/>
    <constraint exp="" desc="" field="record_jurisdiction"/>
    <constraint exp="" desc="" field="record_office"/>
    <constraint exp="" desc="" field="obtained_from"/>
    <constraint exp="" desc="" field="quality"/>
    <constraint exp="" desc="" field="media"/>
    <constraint exp="" desc="" field="color"/>
    <constraint exp="" desc="" field="author"/>
    <constraint exp="" desc="" field="objectType"/>
    <constraint exp="" desc="" field="extension"/>
    <constraint exp="" desc="" field="completed"/>
    <constraint exp="" desc="" field="zdistrict"/>
  </constraintExpressions>
  <expressionfields/>
  <attributeactions>
    <defaultAction value="{00000000-0000-0000-0000-000000000000}" key="Canvas"/>
  </attributeactions>
  <attributetableconfig sortExpression="&quot;job_no&quot;" sortOrder="0" actionWidgetStyle="dropDown">
    <columns>
      <column name="sid" type="field" hidden="0" width="-1"/>
      <column name="map_bk_lot" type="field" hidden="0" width="-1"/>
      <column name="job_no" type="field" hidden="0" width="-1"/>
      <column name="objectid" type="field" hidden="0" width="-1"/>
      <column name="id" type="field" hidden="0" width="-1"/>
      <column name="rev_no" type="field" hidden="0" width="-1"/>
      <column name="job_type" type="field" hidden="0" width="-1"/>
      <column name="job_desc" type="field" hidden="0" width="-1"/>
      <column name="locus_addr" type="field" hidden="0" width="-1"/>
      <column name="town" type="field" hidden="0" width="-1"/>
      <column name="state" type="field" hidden="0" width="-1"/>
      <column name="phone_work" type="field" hidden="0" width="-1"/>
      <column name="phone_home" type="field" hidden="0" width="-1"/>
      <column name="active" type="field" hidden="0" width="-1"/>
      <column name="pins_set" type="field" hidden="0" width="-1"/>
      <column name="date_due" type="field" hidden="0" width="-1"/>
      <column name="date_dep" type="field" hidden="0" width="-1"/>
      <column name="hrs_rs_est" type="field" hidden="0" width="-1"/>
      <column name="hrs_fw_est" type="field" hidden="0" width="-1"/>
      <column name="rate_fw" type="field" hidden="0" width="-1"/>
      <column name="rate_cad" type="field" hidden="0" width="-1"/>
      <column name="rate_rs" type="field" hidden="0" width="-1"/>
      <column name="rate_misc" type="field" hidden="0" width="-1"/>
      <column name="amt_fw" type="field" hidden="0" width="-1"/>
      <column name="amt_rs" type="field" hidden="0" width="-1"/>
      <column name="amt_cad" type="field" hidden="0" width="-1"/>
      <column name="amt_misc" type="field" hidden="0" width="-1"/>
      <column name="amt_total" type="field" hidden="0" width="-1"/>
      <column name="amt_dep" type="field" hidden="0" width="-1"/>
      <column name="date_mylar" type="field" hidden="0" width="-1"/>
      <column name="date_pins" type="field" hidden="0" width="-1"/>
      <column name="date_fw" type="field" hidden="0" width="-1"/>
      <column name="date_cad" type="field" hidden="0" width="-1"/>
      <column name="copies_fw" type="field" hidden="0" width="-1"/>
      <column name="copies_cad" type="field" hidden="0" width="-1"/>
      <column name="to_prelim" type="field" hidden="0" width="-1"/>
      <column name="to_mylar" type="field" hidden="0" width="-1"/>
      <column name="to_pins" type="field" hidden="0" width="-1"/>
      <column name="to_fw" type="field" hidden="0" width="-1"/>
      <column name="to_cad" type="field" hidden="0" width="-1"/>
      <column name="lowtide" type="field" hidden="0" width="-1"/>
      <column type="actions" hidden="1" width="-1"/>
      <column name="area" type="field" hidden="0" width="-1"/>
      <column name="perimeter" type="field" hidden="0" width="-1"/>
      <column name="abutters" type="field" hidden="0" width="-1"/>
      <column name="county" type="field" hidden="0" width="-1"/>
      <column name="zipcode" type="field" hidden="0" width="-1"/>
      <column name="lat_lon" type="field" hidden="0" width="241"/>
      <column name="old_plan" type="field" hidden="0" width="-1"/>
      <column name="plan_no" type="field" hidden="0" width="-1"/>
      <column name="job" type="field" hidden="0" width="-1"/>
      <column name="estimate" type="field" hidden="0" width="-1"/>
      <column name="supp_type" type="field" hidden="0" width="-1"/>
      <column name="scale" type="field" hidden="0" width="-1"/>
      <column name="map_type" type="field" hidden="0" width="-1"/>
      <column name="pls_no" type="field" hidden="0" width="-1"/>
      <column name="objectid3" type="field" hidden="0" width="-1"/>
      <column name="old_plan_no" type="field" hidden="0" width="-1"/>
      <column name="folder_name" type="field" hidden="0" width="-1"/>
      <column name="client_name" type="field" hidden="0" width="-1"/>
      <column name="contact_type" type="field" hidden="0" width="-1"/>
      <column name="contact_addr" type="field" hidden="0" width="-1"/>
      <column name="phone_mobile" type="field" hidden="0" width="-1"/>
      <column name="primary_contact" type="field" hidden="0" width="-1"/>
      <column name="email_primary" type="field" hidden="0" width="-1"/>
      <column name="email_secondary" type="field" hidden="0" width="-1"/>
      <column name="recorded_by" type="field" hidden="0" width="-1"/>
      <column name="planbook_page" type="field" hidden="0" width="-1"/>
      <column name="folder_present" type="field" hidden="0" width="-1"/>
      <column name="date_recorded" type="field" hidden="0" width="-1"/>
      <column name="date_requested" type="field" hidden="0" width="-1"/>
      <column name="date_fw_sched" type="field" hidden="0" width="-1"/>
      <column name="date_estimate_sent" type="field" hidden="0" width="-1"/>
      <column name="hrs_rs_comp" type="field" hidden="0" width="-1"/>
      <column name="hrs_fw_comp" type="field" hidden="0" width="-1"/>
      <column name="hrs_cad_est" type="field" hidden="0" width="-1"/>
      <column name="hrs_cad_comp" type="field" hidden="0" width="-1"/>
      <column name="hrs_misc_est" type="field" hidden="0" width="-1"/>
      <column name="hrs_misc_comp" type="field" hidden="0" width="-1"/>
      <column name="date_prelim" type="field" hidden="0" width="-1"/>
      <column name="date_finalplans" type="field" hidden="0" width="-1"/>
      <column name="date_deeddesc" type="field" hidden="0" width="-1"/>
      <column name="copies_prelim" type="field" hidden="0" width="-1"/>
      <column name="copies_finalplans" type="field" hidden="0" width="-1"/>
      <column name="copies_mylar" type="field" hidden="0" width="-1"/>
      <column name="copies_deeddesc" type="field" hidden="0" width="-1"/>
      <column name="copies_pins" type="field" hidden="0" width="-1"/>
      <column name="to_finalplans" type="field" hidden="0" width="-1"/>
      <column name="to_deeddesc" type="field" hidden="0" width="-1"/>
      <column name="date_invoice1" type="field" hidden="0" width="-1"/>
      <column name="date_invoice2" type="field" hidden="0" width="-1"/>
      <column name="date_invoice3" type="field" hidden="0" width="-1"/>
      <column name="amt_invoice1" type="field" hidden="0" width="-1"/>
      <column name="amt_invoice2" type="field" hidden="0" width="-1"/>
      <column name="amt_invoice3" type="field" hidden="0" width="-1"/>
      <column name="lowtide_hrs" type="field" hidden="0" width="-1"/>
      <column name="sPerimeter" type="field" hidden="0" width="-1"/>
      <column name="client_role" type="field" hidden="0" width="-1"/>
      <column name="folder_type" type="field" hidden="0" width="-1"/>
      <column name="jobSubtype" type="field" hidden="0" width="-1"/>
      <column name="design_type" type="field" hidden="0" width="-1"/>
      <column name="map_subtype" type="field" hidden="0" width="-1"/>
      <column name="objectType" type="field" hidden="0" width="-1"/>
      <column name="document_subtype" type="field" hidden="0" width="-1"/>
      <column name="record_jurisdiction" type="field" hidden="0" width="-1"/>
      <column name="record_office" type="field" hidden="0" width="-1"/>
      <column name="obtained_from" type="field" hidden="0" width="-1"/>
      <column name="quality" type="field" hidden="0" width="-1"/>
      <column name="media" type="field" hidden="0" width="-1"/>
      <column name="color" type="field" hidden="0" width="-1"/>
      <column name="author" type="field" hidden="0" width="-1"/>
      <column name="extension" type="field" hidden="0" width="-1"/>
      <column name="completed" type="field" hidden="0" width="-1"/>
      <column name="zdistrict" type="field" hidden="0" width="-1"/>
    </columns>
  </attributetableconfig>
  <conditionalstyles>
    <rowstyles/>
    <fieldstyles/>
  </conditionalstyles>
  <storedexpressions/>
  <editform tolerant="1">Z:\0 - Settings\GIS\QGIS\plugins\profiles\default318\python\plugins\brsgis_plugin\UI\brs_supplementals.ui</editform>
  <editforminit>formOpen</editforminit>
  <editforminitcodesource>1</editforminitcodesource>
  <editforminitfilepath>Z:\0 - Settings\GIS\QGIS\plugins\profiles\default318\python\plugins\brsgis_plugin\UI\brs_supplementals_init.py</editforminitfilepath>
  <editforminitcode><![CDATA[# -*- coding: utf-8 -*-
"""
QGIS forms can have a Python function that is called when the form is
opened.

Use this function to add extra logic to your forms.

Enter the name of the function in the "Python Init function"
field.
An example follows:
"""
from qgis.PyQt.QtWidgets import QWidget

def my_form_open(dialog, layer, feature):
	geom = feature.geometry()
	control = dialog.findChild(QWidget, "MyLineEdit")
]]></editforminitcode>
  <featformsuppress>1</featformsuppress>
  <editorlayout>uifilelayout</editorlayout>
  <editable>
    <field name="__gid" editable="1"/>
    <field name="abutters" editable="1"/>
    <field name="active" editable="1"/>
    <field name="amt_cad" editable="1"/>
    <field name="amt_dep" editable="1"/>
    <field name="amt_fw" editable="1"/>
    <field name="amt_invo_1" editable="1"/>
    <field name="amt_invo_2" editable="1"/>
    <field name="amt_invoic" editable="1"/>
    <field name="amt_invoice1" editable="1"/>
    <field name="amt_invoice2" editable="1"/>
    <field name="amt_invoice3" editable="1"/>
    <field name="amt_misc" editable="1"/>
    <field name="amt_rs" editable="1"/>
    <field name="amt_total" editable="1"/>
    <field name="area" editable="1"/>
    <field name="author" editable="1"/>
    <field name="centroidxy" editable="1"/>
    <field name="client_nam" editable="1"/>
    <field name="client_name" editable="1"/>
    <field name="client_rol" editable="1"/>
    <field name="client_role" editable="1"/>
    <field name="color" editable="1"/>
    <field name="completed" editable="1"/>
    <field name="contact_ad" editable="1"/>
    <field name="contact_addr" editable="1"/>
    <field name="contact_ty" editable="1"/>
    <field name="contact_type" editable="1"/>
    <field name="copies_cad" editable="1"/>
    <field name="copies_dee" editable="1"/>
    <field name="copies_deeddesc" editable="1"/>
    <field name="copies_fin" editable="1"/>
    <field name="copies_finalplans" editable="1"/>
    <field name="copies_fw" editable="1"/>
    <field name="copies_myl" editable="1"/>
    <field name="copies_mylar" editable="1"/>
    <field name="copies_pin" editable="1"/>
    <field name="copies_pins" editable="1"/>
    <field name="copies_pre" editable="1"/>
    <field name="copies_prelim" editable="1"/>
    <field name="county" editable="0"/>
    <field name="date_cad" editable="1"/>
    <field name="date_deedd" editable="1"/>
    <field name="date_deeddesc" editable="1"/>
    <field name="date_dep" editable="1"/>
    <field name="date_due" editable="1"/>
    <field name="date_estim" editable="1"/>
    <field name="date_estimate_sent" editable="1"/>
    <field name="date_final" editable="1"/>
    <field name="date_finalplans" editable="1"/>
    <field name="date_fw" editable="1"/>
    <field name="date_fw_sc" editable="1"/>
    <field name="date_fw_sched" editable="1"/>
    <field name="date_inv_1" editable="1"/>
    <field name="date_inv_2" editable="1"/>
    <field name="date_invoi" editable="1"/>
    <field name="date_invoice1" editable="1"/>
    <field name="date_invoice2" editable="1"/>
    <field name="date_invoice3" editable="1"/>
    <field name="date_mylar" editable="1"/>
    <field name="date_pins" editable="1"/>
    <field name="date_preli" editable="1"/>
    <field name="date_prelim" editable="1"/>
    <field name="date_recor" editable="1"/>
    <field name="date_recorded" editable="1"/>
    <field name="date_reque" editable="1"/>
    <field name="date_requested" editable="1"/>
    <field name="design_typ" editable="1"/>
    <field name="design_type" editable="1"/>
    <field name="did" editable="1"/>
    <field name="document_subtype" editable="1"/>
    <field name="document_t" editable="1"/>
    <field name="document_type" editable="1"/>
    <field name="email_prim" editable="1"/>
    <field name="email_primary" editable="1"/>
    <field name="email_seco" editable="1"/>
    <field name="email_secondary" editable="1"/>
    <field name="estimate" editable="1"/>
    <field name="extension" editable="1"/>
    <field name="featureType" editable="1"/>
    <field name="folder_nam" editable="1"/>
    <field name="folder_name" editable="0"/>
    <field name="folder_pre" editable="1"/>
    <field name="folder_present" editable="1"/>
    <field name="folder_typ" editable="1"/>
    <field name="folder_type" editable="1"/>
    <field name="gid" editable="1"/>
    <field name="hid" editable="1"/>
    <field name="hrs_cad_co" editable="1"/>
    <field name="hrs_cad_comp" editable="1"/>
    <field name="hrs_cad_es" editable="1"/>
    <field name="hrs_cad_est" editable="1"/>
    <field name="hrs_fw_com" editable="1"/>
    <field name="hrs_fw_comp" editable="1"/>
    <field name="hrs_fw_est" editable="1"/>
    <field name="hrs_misc_c" editable="1"/>
    <field name="hrs_misc_comp" editable="1"/>
    <field name="hrs_misc_e" editable="1"/>
    <field name="hrs_misc_est" editable="1"/>
    <field name="hrs_rs_com" editable="1"/>
    <field name="hrs_rs_comp" editable="1"/>
    <field name="hrs_rs_est" editable="1"/>
    <field name="id" editable="1"/>
    <field name="job" editable="1"/>
    <field name="jobSubtype" editable="1"/>
    <field name="jobType" editable="1"/>
    <field name="job_desc" editable="1"/>
    <field name="job_no" editable="1"/>
    <field name="job_subtype" editable="1"/>
    <field name="job_type" editable="1"/>
    <field name="jobsubtype" editable="1"/>
    <field name="kid" editable="1"/>
    <field name="lat_lon" editable="0"/>
    <field name="locus_addr" editable="1"/>
    <field name="lowtide" editable="1"/>
    <field name="lowtide_hr" editable="1"/>
    <field name="lowtide_hrs" editable="1"/>
    <field name="map_bk_lot" editable="0"/>
    <field name="map_subtyp" editable="1"/>
    <field name="map_subtype" editable="1"/>
    <field name="map_type" editable="1"/>
    <field name="media" editable="1"/>
    <field name="mid" editable="1"/>
    <field name="objectType" editable="1"/>
    <field name="objectid" editable="1"/>
    <field name="objectid3" editable="1"/>
    <field name="objecttype" editable="1"/>
    <field name="obtained_f" editable="1"/>
    <field name="obtained_from" editable="1"/>
    <field name="old_plan" editable="1"/>
    <field name="old_plan_n" editable="1"/>
    <field name="old_plan_no" editable="1"/>
    <field name="perimeter" editable="1"/>
    <field name="phone_home" editable="1"/>
    <field name="phone_mobi" editable="1"/>
    <field name="phone_mobile" editable="1"/>
    <field name="phone_work" editable="1"/>
    <field name="pid" editable="1"/>
    <field name="pins_set" editable="1"/>
    <field name="plan_no" editable="1"/>
    <field name="planbook_p" editable="1"/>
    <field name="planbook_page" editable="1"/>
    <field name="pls_no" editable="1"/>
    <field name="primary_co" editable="1"/>
    <field name="primary_contact" editable="1"/>
    <field name="qid" editable="1"/>
    <field name="quality" editable="1"/>
    <field name="rate_cad" editable="1"/>
    <field name="rate_fw" editable="1"/>
    <field name="rate_misc" editable="1"/>
    <field name="rate_rs" editable="1"/>
    <field name="record_jurisdiction" editable="1"/>
    <field name="record_office" editable="1"/>
    <field name="recorded_1" editable="1"/>
    <field name="recorded_b" editable="1"/>
    <field name="recorded_by" editable="1"/>
    <field name="recorded_i" editable="1"/>
    <field name="recorded_in_county" editable="1"/>
    <field name="recorded_in_office" editable="1"/>
    <field name="rev_no" editable="1"/>
    <field name="rid" editable="1"/>
    <field name="sPerimeter" editable="1"/>
    <field name="scale" editable="1"/>
    <field name="sid" editable="1"/>
    <field name="sperimeter" editable="1"/>
    <field name="state" editable="1"/>
    <field name="supp_id" editable="1"/>
    <field name="supp_type" editable="0"/>
    <field name="tid" editable="1"/>
    <field name="to_cad" editable="1"/>
    <field name="to_deeddes" editable="1"/>
    <field name="to_deeddesc" editable="1"/>
    <field name="to_finalpl" editable="1"/>
    <field name="to_finalplans" editable="1"/>
    <field name="to_fw" editable="1"/>
    <field name="to_mylar" editable="1"/>
    <field name="to_pins" editable="1"/>
    <field name="to_prelim" editable="1"/>
    <field name="town" editable="1"/>
    <field name="zdistrict" editable="1"/>
    <field name="zip" editable="1"/>
    <field name="zipcode" editable="0"/>
  </editable>
  <labelOnTop>
    <field name="__gid" labelOnTop="0"/>
    <field name="abutters" labelOnTop="0"/>
    <field name="active" labelOnTop="0"/>
    <field name="amt_cad" labelOnTop="0"/>
    <field name="amt_dep" labelOnTop="0"/>
    <field name="amt_fw" labelOnTop="0"/>
    <field name="amt_invo_1" labelOnTop="0"/>
    <field name="amt_invo_2" labelOnTop="0"/>
    <field name="amt_invoic" labelOnTop="0"/>
    <field name="amt_invoice1" labelOnTop="0"/>
    <field name="amt_invoice2" labelOnTop="0"/>
    <field name="amt_invoice3" labelOnTop="0"/>
    <field name="amt_misc" labelOnTop="0"/>
    <field name="amt_rs" labelOnTop="0"/>
    <field name="amt_total" labelOnTop="0"/>
    <field name="area" labelOnTop="0"/>
    <field name="author" labelOnTop="0"/>
    <field name="centroidxy" labelOnTop="0"/>
    <field name="client_nam" labelOnTop="0"/>
    <field name="client_name" labelOnTop="0"/>
    <field name="client_rol" labelOnTop="0"/>
    <field name="client_role" labelOnTop="0"/>
    <field name="color" labelOnTop="0"/>
    <field name="completed" labelOnTop="0"/>
    <field name="contact_ad" labelOnTop="0"/>
    <field name="contact_addr" labelOnTop="0"/>
    <field name="contact_ty" labelOnTop="0"/>
    <field name="contact_type" labelOnTop="0"/>
    <field name="copies_cad" labelOnTop="0"/>
    <field name="copies_dee" labelOnTop="0"/>
    <field name="copies_deeddesc" labelOnTop="0"/>
    <field name="copies_fin" labelOnTop="0"/>
    <field name="copies_finalplans" labelOnTop="0"/>
    <field name="copies_fw" labelOnTop="0"/>
    <field name="copies_myl" labelOnTop="0"/>
    <field name="copies_mylar" labelOnTop="0"/>
    <field name="copies_pin" labelOnTop="0"/>
    <field name="copies_pins" labelOnTop="0"/>
    <field name="copies_pre" labelOnTop="0"/>
    <field name="copies_prelim" labelOnTop="0"/>
    <field name="county" labelOnTop="0"/>
    <field name="date_cad" labelOnTop="0"/>
    <field name="date_deedd" labelOnTop="0"/>
    <field name="date_deeddesc" labelOnTop="0"/>
    <field name="date_dep" labelOnTop="0"/>
    <field name="date_due" labelOnTop="0"/>
    <field name="date_estim" labelOnTop="0"/>
    <field name="date_estimate_sent" labelOnTop="0"/>
    <field name="date_final" labelOnTop="0"/>
    <field name="date_finalplans" labelOnTop="0"/>
    <field name="date_fw" labelOnTop="0"/>
    <field name="date_fw_sc" labelOnTop="0"/>
    <field name="date_fw_sched" labelOnTop="0"/>
    <field name="date_inv_1" labelOnTop="0"/>
    <field name="date_inv_2" labelOnTop="0"/>
    <field name="date_invoi" labelOnTop="0"/>
    <field name="date_invoice1" labelOnTop="0"/>
    <field name="date_invoice2" labelOnTop="0"/>
    <field name="date_invoice3" labelOnTop="0"/>
    <field name="date_mylar" labelOnTop="0"/>
    <field name="date_pins" labelOnTop="0"/>
    <field name="date_preli" labelOnTop="0"/>
    <field name="date_prelim" labelOnTop="0"/>
    <field name="date_recor" labelOnTop="0"/>
    <field name="date_recorded" labelOnTop="0"/>
    <field name="date_reque" labelOnTop="0"/>
    <field name="date_requested" labelOnTop="0"/>
    <field name="design_typ" labelOnTop="0"/>
    <field name="design_type" labelOnTop="0"/>
    <field name="did" labelOnTop="0"/>
    <field name="document_subtype" labelOnTop="0"/>
    <field name="document_t" labelOnTop="0"/>
    <field name="document_type" labelOnTop="0"/>
    <field name="email_prim" labelOnTop="0"/>
    <field name="email_primary" labelOnTop="0"/>
    <field name="email_seco" labelOnTop="0"/>
    <field name="email_secondary" labelOnTop="0"/>
    <field name="estimate" labelOnTop="0"/>
    <field name="extension" labelOnTop="0"/>
    <field name="featureType" labelOnTop="0"/>
    <field name="folder_nam" labelOnTop="0"/>
    <field name="folder_name" labelOnTop="0"/>
    <field name="folder_pre" labelOnTop="0"/>
    <field name="folder_present" labelOnTop="0"/>
    <field name="folder_typ" labelOnTop="0"/>
    <field name="folder_type" labelOnTop="0"/>
    <field name="gid" labelOnTop="0"/>
    <field name="hid" labelOnTop="0"/>
    <field name="hrs_cad_co" labelOnTop="0"/>
    <field name="hrs_cad_comp" labelOnTop="0"/>
    <field name="hrs_cad_es" labelOnTop="0"/>
    <field name="hrs_cad_est" labelOnTop="0"/>
    <field name="hrs_fw_com" labelOnTop="0"/>
    <field name="hrs_fw_comp" labelOnTop="0"/>
    <field name="hrs_fw_est" labelOnTop="0"/>
    <field name="hrs_misc_c" labelOnTop="0"/>
    <field name="hrs_misc_comp" labelOnTop="0"/>
    <field name="hrs_misc_e" labelOnTop="0"/>
    <field name="hrs_misc_est" labelOnTop="0"/>
    <field name="hrs_rs_com" labelOnTop="0"/>
    <field name="hrs_rs_comp" labelOnTop="0"/>
    <field name="hrs_rs_est" labelOnTop="0"/>
    <field name="id" labelOnTop="0"/>
    <field name="job" labelOnTop="0"/>
    <field name="jobSubtype" labelOnTop="0"/>
    <field name="jobType" labelOnTop="0"/>
    <field name="job_desc" labelOnTop="0"/>
    <field name="job_no" labelOnTop="0"/>
    <field name="job_subtype" labelOnTop="0"/>
    <field name="job_type" labelOnTop="0"/>
    <field name="jobsubtype" labelOnTop="0"/>
    <field name="kid" labelOnTop="0"/>
    <field name="lat_lon" labelOnTop="0"/>
    <field name="locus_addr" labelOnTop="0"/>
    <field name="lowtide" labelOnTop="0"/>
    <field name="lowtide_hr" labelOnTop="0"/>
    <field name="lowtide_hrs" labelOnTop="0"/>
    <field name="map_bk_lot" labelOnTop="0"/>
    <field name="map_subtyp" labelOnTop="0"/>
    <field name="map_subtype" labelOnTop="0"/>
    <field name="map_type" labelOnTop="0"/>
    <field name="media" labelOnTop="0"/>
    <field name="mid" labelOnTop="0"/>
    <field name="objectType" labelOnTop="0"/>
    <field name="objectid" labelOnTop="0"/>
    <field name="objectid3" labelOnTop="0"/>
    <field name="objecttype" labelOnTop="0"/>
    <field name="obtained_f" labelOnTop="0"/>
    <field name="obtained_from" labelOnTop="0"/>
    <field name="old_plan" labelOnTop="0"/>
    <field name="old_plan_n" labelOnTop="0"/>
    <field name="old_plan_no" labelOnTop="0"/>
    <field name="perimeter" labelOnTop="0"/>
    <field name="phone_home" labelOnTop="0"/>
    <field name="phone_mobi" labelOnTop="0"/>
    <field name="phone_mobile" labelOnTop="0"/>
    <field name="phone_work" labelOnTop="0"/>
    <field name="pid" labelOnTop="0"/>
    <field name="pins_set" labelOnTop="0"/>
    <field name="plan_no" labelOnTop="0"/>
    <field name="planbook_p" labelOnTop="0"/>
    <field name="planbook_page" labelOnTop="0"/>
    <field name="pls_no" labelOnTop="0"/>
    <field name="primary_co" labelOnTop="0"/>
    <field name="primary_contact" labelOnTop="0"/>
    <field name="qid" labelOnTop="0"/>
    <field name="quality" labelOnTop="0"/>
    <field name="rate_cad" labelOnTop="0"/>
    <field name="rate_fw" labelOnTop="0"/>
    <field name="rate_misc" labelOnTop="0"/>
    <field name="rate_rs" labelOnTop="0"/>
    <field name="record_jurisdiction" labelOnTop="0"/>
    <field name="record_office" labelOnTop="0"/>
    <field name="recorded_1" labelOnTop="0"/>
    <field name="recorded_b" labelOnTop="0"/>
    <field name="recorded_by" labelOnTop="0"/>
    <field name="recorded_i" labelOnTop="0"/>
    <field name="recorded_in_county" labelOnTop="0"/>
    <field name="recorded_in_office" labelOnTop="0"/>
    <field name="rev_no" labelOnTop="0"/>
    <field name="rid" labelOnTop="0"/>
    <field name="sPerimeter" labelOnTop="0"/>
    <field name="scale" labelOnTop="0"/>
    <field name="sid" labelOnTop="0"/>
    <field name="sperimeter" labelOnTop="0"/>
    <field name="state" labelOnTop="0"/>
    <field name="supp_id" labelOnTop="0"/>
    <field name="supp_type" labelOnTop="0"/>
    <field name="tid" labelOnTop="0"/>
    <field name="to_cad" labelOnTop="0"/>
    <field name="to_deeddes" labelOnTop="0"/>
    <field name="to_deeddesc" labelOnTop="0"/>
    <field name="to_finalpl" labelOnTop="0"/>
    <field name="to_finalplans" labelOnTop="0"/>
    <field name="to_fw" labelOnTop="0"/>
    <field name="to_mylar" labelOnTop="0"/>
    <field name="to_pins" labelOnTop="0"/>
    <field name="to_prelim" labelOnTop="0"/>
    <field name="town" labelOnTop="0"/>
    <field name="zdistrict" labelOnTop="0"/>
    <field name="zip" labelOnTop="0"/>
    <field name="zipcode" labelOnTop="0"/>
  </labelOnTop>
  <dataDefinedFieldProperties/>
  <widgets>
    <widget name="fk_jobs_contacts">
      <config type="Map">
        <Option name="nm-rel" value="" type="QString"/>
      </config>
    </widget>
  </widgets>
  <previewExpression>"job_no"</previewExpression>
  <mapTip></mapTip>
  <layerGeometryType>2</layerGeometryType>
</qgis>
