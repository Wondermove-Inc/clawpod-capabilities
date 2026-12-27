CREATE TABLE [dbo].[고객 정보](
	[고객ID] [int] IDENTITY(1,1) NOT NULL,
	[이름] [nvarchar](50) NOT NULL,
 CONSTRAINT [PK] PRIMARY KEY CLUSTERED ([고객ID] ASC) WITH (PAD_INDEX = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
CREATE TABLE [dbo].[주문]([주문ID] [int] NOT NULL PRIMARY KEY, [고객ID] [int] NOT NULL, [합계] AS ([단가]*[수량]), [단가] [money], [수량] [int])
GO
ALTER TABLE [dbo].[주문]  WITH CHECK ADD  CONSTRAINT [FK] FOREIGN KEY([고객ID])
REFERENCES [dbo].[고객 정보] ([고객ID])
GO
ALTER TABLE [dbo].[주문] CHECK CONSTRAINT [FK]
GO
EXEC sys.sp_addextendedproperty @name=N'MS_Description', @value=N'고객 이름', @level0type=N'SCHEMA',@level0name=N'dbo', @level1type=N'TABLE',@level1name=N'고객 정보', @level2type=N'COLUMN',@level2name=N'이름'
GO
